#!/usr/bin/env python3
"""Collect the owner's annual records through explicitly connected local providers.

Standard-library orchestrator; optional pinned CLIs provide network/session access.
No credentials, client patching, cookie extraction, posting or private-message APIs.
"""
from __future__ import annotations
import argparse
from contextlib import contextmanager
import datetime as dt
import hashlib
import ipaddress
import socket
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit, urlunsplit
import urllib.request
from zoneinfo import ZoneInfo

PLATFORMS = ('wechat', 'xiaohongshu', 'douyin', 'bilibili')
PACKAGES = {'wechat': ('@agent-wechat/cli@4.3.0', 'wx', (24,16,0)),
            'web': ('@jackwener/opencli@2.1.0', 'opencli', (20,18,1))}
LOGIN_URLS = {'xiaohongshu': 'https://creator.xiaohongshu.com/', 'douyin': 'https://creator.douyin.com/',
              'bilibili': 'https://passport.bilibili.com/login'}
EXTENSION_URL = 'https://chromewebstore.google.com/detail/opencli/ildkmabpimmkaediidaifkhjpohdnifk'

class IntakeError(Exception):
    def __init__(self, state, message):
        self.state = state
        super().__init__(message)


def private_dir(path):
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    path.chmod(0o700)
    return path


def save(path, data):
    private_dir(path.parent)
    fd, temp = tempfile.mkstemp(prefix='.intake-', dir=str(path.parent))
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2)
        os.replace(temp, path)
        path.chmod(0o600)
    finally:
        if os.path.exists(temp): os.unlink(temp)


def load(path, default=None):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else default


@contextmanager
def run_lock(workspace):
    private_dir(workspace)
    lock=workspace/'.collection-lock'
    try:lock.mkdir(mode=0o700)
    except FileExistsError:raise IntakeError('busy','Another collection owns this workspace. If a process crashed, verify it stopped before removing .collection-lock.')
    try:yield
    finally:lock.rmdir()


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def clean_url(raw):
    try:
        value = urlsplit(str(raw or ''))
        if value.scheme != 'https' or not value.hostname or value.username or value.password: return ''
        return urlunsplit((value.scheme, value.netloc, value.path, '', ''))
    except ValueError: return ''


def safe_id(value):
    value = str(value or '')
    if not value or len(value) > 256 or not re.fullmatch(r'[\w.\-:@]+', value):
        raise IntakeError('invalid_response', 'Invalid account/content identifier from provider')
    return value


def key_for(platform, account):
    return platform+'-'+hashlib.sha256(account.encode()).hexdigest()[:16]


def unwrap(data):
    if isinstance(data, dict) and 'data' in data and ('ok' in data or 'success' in data):
        if data.get('ok') is False or data.get('success') is False:
            raise IntakeError('provider_error', 'Provider returned unsuccessful operation')
        return data['data']
    return data


def rows(data):
    data = unwrap(data)
    if isinstance(data, list): return data
    if isinstance(data, dict):
        for name in ('items', 'rows', 'results'):
            if isinstance(data.get(name), list): return data[name]
        return [data]
    raise IntakeError('invalid_response', 'Expected provider records')


def classify(message):
    text = str(message).lower()
    if 'counts_not_loaded' in text:return 'metrics_unavailable'
    if 'daemon_not_running' in text:return 'needs_daemon'
    if 'moments_media_source_not_allowed' in text:return 'media_destination_rejected'
    if 'moment_media_full_not_offered' in text:return 'thumbnail_only'
    if any(x in text for x in ('captcha', 'risk_control', 'security_block', '风控', '人机', '验证失败', '412', '429')): return 'rate_limited'
    if any(x in text for x in ('extension', 'bridge', 'no browser', 'browser not', 'econnrefused')): return 'needs_browser_bridge'
    if any(x in text for x in ('auth_required', 'not logged', 'unauthorized', '登录', '401', '403', 'not authenticated')): return 'needs_login'
    return 'provider_error'


class Runner:
    def __init__(self, workspace): self.workspace = workspace

    def executable(self, group):
        _, name, _ = PACKAGES[group]
        local = self.workspace/'runtime'/group/'node_modules'/'.bin'/(name+'.cmd' if os.name == 'nt' else name)
        if local.is_file(): return str(local)
        found = shutil.which(name)
        if not found: raise IntakeError('needs_setup', 'Provider not installed: '+name)
        return found

    def invoke(self, group, args, timeout=60, interactive=False):
        command = [self.executable(group), *map(str,args)]
        env = os.environ.copy()
        # Keep provider state local; inherit only an explicitly configured existing bridge.
        if group == 'web':
            env.setdefault('OPENCLI_CONFIG_DIR', str(private_dir(self.workspace/'runtime'/'opencli-state')))
        env['NO_COLOR'] = '1' 
        try:
            if interactive:
                result = subprocess.run(command, timeout=timeout, env=env)
                if result.returncode: raise IntakeError('needs_login', 'Login did not finish; resume after approval in the provider window')
                return None
            result = subprocess.run(command, capture_output=True, text=True, timeout=timeout, env=env)
        except subprocess.TimeoutExpired:
            raise IntakeError('timeout', 'Provider operation timed out; checkpoint retained')
        except OSError:
            raise IntakeError('needs_setup', 'Cannot execute provider')
        # Do not include raw stderr/stdout in logs: providers may print account or session data.
        if result.returncode:
            raise IntakeError(classify(result.stderr+' '+result.stdout), 'Provider failed; inspect its local UI, then retry')
        try: return unwrap(json.loads(result.stdout))
        except (ValueError, TypeError): raise IntakeError('invalid_response', 'Provider did not return a JSON document; version or bridge may be incompatible')

    def wx(self, args, account=None, **kwargs):
        isolated = ['--data-dir',str(self.workspace/'runtime'/'wx-state')] if (self.workspace/'runtime'/'.wx-isolated').exists() else []
        return self.invoke('wechat', ['--json', *isolated, *(['--account',account] if account else []), *args], **kwargs)

    def web(self, platform, args, **kwargs):
        return self.invoke('web', [platform, *args, '--format','json'], **kwargs)


def identity(runner, platform, account=None):
    if platform == 'wechat':
        if not account: raise IntakeError('needs_account', 'Select a profile from accounts; no default account is guessed')
        data = runner.wx(['accounts','get',account], account)
        if not isinstance(data,dict) or data.get('authenticated') is not True:
            raise IntakeError('needs_login', 'Selected WeChat profile is not authenticated')
        own = safe_id(data.get('ownUsername'))
        return {'id':own, 'name':str(data.get('alias') or own), 'profile':safe_id(data.get('id') or account), 'proof':'authenticated_ownUsername'}
    data = rows(runner.web(platform, ['whoami']))
    if len(data) != 1: raise IntakeError('invalid_response', 'Expected exactly one logged-in identity')
    item = data[0]
    if item.get('logged_in') is False:raise IntakeError('needs_login','Provider reports no active login')
    own = str(item.get('id') or item.get('uid') or '')
    name = str(item.get('username') or item.get('nickname') or item.get('name') or '')
    if not own and platform == 'xiaohongshu' and name:
        # This provider's creator identity has no ID. Bind to a session-name fingerprint,
        # and only read the self-only creator endpoint; never claim name proves a public UID.
        own = 'creator-'+hashlib.sha256(name.encode()).hexdigest()[:24]
    if not own: raise IntakeError('needs_login', 'No identity returned by logged-in self endpoint')
    return {'id':safe_id(own), 'name':name, 'proof':'self_endpoint'}


def discover_xhs_profile(runner):
    """Read only the authenticated sidebar's own-profile link, never suggested users."""
    session='annual-footprints-own-profile'
    script=r"""(() => {
      const links=[...document.querySelectorAll('a[href]')].filter(a => {
        const text=(a.innerText || a.textContent || '').trim();
        return text === '我' && /^\/user\/profile\/[A-Za-z0-9_-]+\/?$/.test(new URL(a.href, location.href).pathname);
      });
      return links.map(link => link.href);
    })()"""
    try:
        runner.invoke('web',['browser','open','--session',session,'https://www.xiaohongshu.com/explore'],timeout=45)
        result=None
        for attempt in range(3):
            result=runner.invoke('web',['browser','eval','--session',session,script],timeout=15)
            if result:break
            if attempt<2:time.sleep(1)
        if isinstance(result,str):result=[result]
        if not isinstance(result,list) or not result or len(result)>32:
            raise IntakeError('needs_profile_url','Own profile link not found. Confirm the signed-in web account, or supply --own-profile-url')
        unique=set()
        for raw in result:
            if not isinstance(raw,str):raise IntakeError('invalid_profile_url','Own-profile navigation returned invalid data')
            url=urlsplit(raw)
            if url.scheme!='https' or url.hostname!='www.xiaohongshu.com' or url.username or url.password or not re.fullmatch(r'/user/profile/[A-Za-z0-9_-]+/?',url.path):
                raise IntakeError('invalid_profile_url','Own-profile navigation returned an unexpected URL')
            unique.add(clean_url(raw).rstrip('/'))
        if len(unique)!=1:raise IntakeError('ambiguous_account','Multiple distinct own-profile links; ask the user rather than choosing')
        return unique.pop()
    finally:
        try:runner.invoke('web',['browser','close','--session',session],timeout=15)
        except IntakeError:pass


def read_xhs_note_body(runner, url, note_id):
    """Read the verified own note panel when nonessential interaction counts failed."""
    parsed=urlsplit(url)
    if parsed.scheme!='https' or parsed.hostname!='www.xiaohongshu.com' or parsed.username or parsed.password or parsed.path.rstrip('/').split('/')[-1]!=note_id:
        raise IntakeError('account_mismatch','Note URL does not match the verified own note')
    session='annual-footprints-note-'+hashlib.sha256(note_id.encode()).hexdigest()[:12]
    script=r"""(() => {
      const expected=__ID__;
      const id=location.pathname.split('/').filter(Boolean).pop();
      if(location.hostname!=='www.xiaohongshu.com' || id!==expected)return null;
      const scope=document.querySelector('#noteContainer');
      const node=scope ? scope.querySelector('#detail-desc, .desc, .note-text') : document.querySelector('#detail-desc');
      return node ? {id, text:(node.innerText || node.textContent || '').trim()} : null;
    })()""".replace('__ID__',json.dumps(note_id))
    try:
        runner.invoke('web',['browser','open','--session',session,url],timeout=45)
        data=runner.invoke('web',['browser','eval','--session',session,script],timeout=15)
        if not isinstance(data,dict) or data.get('id')!=note_id:
            raise IntakeError('detail_unavailable','Verified note panel is not available; no recommendations or comments read')
        return str(data.get('text') or '')
    finally:
        try:runner.invoke('web',['browser','close','--session',session],timeout=15)
        except IntakeError:pass


def epoch(value, unit=1):
    try:
        number=float(value)/unit
        if number <= 0: return None
        return dt.datetime.fromtimestamp(number,dt.timezone.utc).isoformat()
    except (TypeError,ValueError,OverflowError,OSError): return None


def parse_date(value, timezone='Asia/Shanghai'):
    value=str(value or '').strip().replace('发布于','').strip()
    for fmt in ('%Y年%m月%d日 %H:%M', '%Y-%m-%d %H:%M:%S', '%Y/%m/%d %H:%M:%S', '%Y/%m/%d %H:%M'):
        try: return dt.datetime.strptime(value,fmt).replace(tzinfo=ZoneInfo(timezone)).isoformat()
        except ValueError: pass
    try:
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}', value): return value
        parsed=dt.datetime.fromisoformat(value.replace('Z','+00:00'))
        return parsed.isoformat() if parsed.tzinfo else None
    except ValueError:return None


def record(platform, account, content_id, title='', text='', date=None, url='', kind='post', state='published', coverage='description'):
    out={'platform':platform,'account_id':account,'id':safe_id(content_id),'kind':kind,'authorship':'unknown',
         'state':state,'title':str(title or ''),'text':str(text or ''),'source_url':clean_url(url),'media':[],
         'text_coverage':coverage,'collected_at':now()}
    if date:
        out['published_date' if len(date)==10 else 'published_at']=date
    return out


class WeChatProvider:
    def __init__(self, runner, ident): self.runner,self.ident=runner,ident
    def page(self, cursor, size):
        args=['moments','list','--author',self.ident['id'],'--limit',str(size),'--refresh']
        if cursor:args+=['--before',str(cursor)]
        data=self.runner.wx(args,self.ident['profile'])
        if not isinstance(data,dict) or not isinstance(data.get('items'),list):
            raise IntakeError('invalid_response','WeChat album response is incompatible')
        output=[]
        for item in data['items']:
            if item.get('author') != self.ident['id']: continue
            if item.get('deleted'): continue
            row=record('wechat',self.ident['id'],item.get('id'),text=item.get('text'),date=epoch(item.get('createdAt',item.get('created_at'))),kind=str(item.get('kind') or 'post'),coverage='body')
            for index,media in enumerate(item.get('media',[])):
                row['media'].append({'kind':str(media.get('kind') or 'image').lower(),'index':int(media.get('index',index)),'status':'not_downloaded','full':media.get('full',True)})
            output.append(row)
        next_cursor=data.get('next')
        return output,next_cursor, next_cursor is None, {'provider_notice':bool(data.get('notice')),'scope':'own_album','newest_first':True}
    def media(self, row, item, destination):
        return self.runner.wx(['moments','media',row['id'],str(item['index']),*(['--thumb'] if item.get('full') is False else []),'-o',str(destination)],self.ident['profile'])


class WebProvider:
    def __init__(self, runner, platform, ident):
        self.runner,self.platform,self.ident=runner,platform,ident
        self.note_urls={}
        self.note_urls_loaded=False
    def load_note_urls(self):
        if not self.ident.get('own_profile_url'):raise IntakeError('needs_profile_url','Confirm your own Xiaohongshu profile URL to bind a stable account')
        if not self.note_urls_loaded:
            profile_rows=rows(self.runner.web('xiaohongshu',['user',self.ident['own_profile_url'],'--limit','1000','--timeout','120'],timeout=150))
            # Keep signed navigation URLs only in memory, not records/checkpoints/logs.
            for item in profile_rows:
                if item.get('id') and item.get('url'):
                    url=urlsplit(item['url'])
                    if url.scheme=='https' and url.hostname=='www.xiaohongshu.com':self.note_urls[str(item['id'])]=item['url']
            self.note_urls_loaded=True
    def enrich(self, records):
        if self.platform!='xiaohongshu' or not records:return
        self.load_note_urls()
        for row in records:
            url=self.note_urls.get(row['id'])
            if not url:continue
            try:
                detail=rows(self.runner.web('xiaohongshu',['note',url],timeout=60))
                fields={str(item.get('field')):item.get('value') for item in detail}
                if fields.get('content'):
                    row['text']=str(fields['content']);row['text_coverage']='body';row.pop('detail_state',None)
            except IntakeError as error:
                if error.state in ('needs_login','rate_limited'):raise
                if error.state=='metrics_unavailable':
                    try:
                        text=read_xhs_note_body(self.runner,url,row['id'])
                        if text:
                            row.update(text=text,text_coverage='body',detail_note='body_read_without_metrics')
                            row.pop('detail_state',None)
                            continue
                    except IntakeError as fallback:
                        if fallback.state in ('needs_login','rate_limited'):raise
                        row['detail_state']=fallback.state
                        continue
                row['detail_state']=error.state
    def media_bundle(self, row, state_dir):
        folder=private_dir(state_dir/'media'/hashlib.sha256(row['id'].encode()).hexdigest()[:24])
        if self.platform=='xiaohongshu':
            self.load_note_urls()
            url=self.note_urls.get(row['id'])
            if not url:raise IntakeError('media_unavailable','No readable own note URL')
            self.runner.web('xiaohongshu',['download',url,'--output',str(folder)],timeout=180)
            found=[]
            for file in folder.rglob('*'):
                if file.is_file() and not file.is_symlink() and file.resolve().is_relative_to(folder.resolve()) and file.suffix.lower() in ('.jpg','.jpeg','.png','.webp','.mp4'):
                    file.chmod(0o600)
                    found.append({'kind':'video' if file.suffix.lower()=='.mp4' else 'image','path':file.relative_to(state_dir).as_posix(),'status':'available'})
            return found
        if self.platform=='bilibili':
            found=[]
            for item in row.get('media',[]):
                url=item.get('url','');host=urlsplit(url).hostname or ''
                if not (host=='hdslb.com' or host.endswith('.hdslb.com')):continue
                class Guard(urllib.request.HTTPRedirectHandler):
                    def redirect_request(self,request,fp,code,msg,headers,newurl):
                        dest=urlsplit(newurl);target=dest.hostname or ''
                        if dest.scheme!='https' or not (target=='hdslb.com' or target.endswith('.hdslb.com')):
                            raise IntakeError('media_unavailable','Media redirect left allowed CDN')
                        return super().redirect_request(request,fp,code,msg,headers,newurl)
                try:
                    with urllib.request.build_opener(Guard()).open(urllib.request.Request(url,headers={'User-Agent':'AnnualFootprints/1.1'}),timeout=20) as response:
                        blob=response.read(5*1024*1024+1)
                    if len(blob)>5*1024*1024:continue
                    ext='.png' if blob.startswith(b'\x89PNG') else '.jpg' if blob.startswith(b'\xff\xd8\xff') else '.webp' if blob[:4]==b'RIFF' and blob[8:12]==b'WEBP' else None
                    if not ext:continue
                    file=folder/('cover'+ext)
                    if not file.exists():
                        with file.open('xb') as stream:stream.write(blob)
                    file.chmod(0o600)
                    found.append({'kind':'image','url':url,'path':file.relative_to(state_dir).as_posix(),'status':'available'})
                except OSError:continue
            return found
        return []
    def page(self, cursor, size):
        platform=self.platform; output=[]
        if platform == 'bilibili':
            page=int(cursor or 1)
            data=rows(self.runner.web(platform,['user-videos',self.ident['id'],'--page',str(page),'--limit',str(size),'--order','pubdate']))
            for item in data:
                row=record(platform,self.ident['id'],item.get('bvid'),item.get('title'),item.get('desc'),epoch(item.get('created_ts')) or parse_date(item.get('date')),item.get('url'),kind='video',coverage='description_not_transcript')
                if item.get('cover'):row['media']=[{'kind':'image','url':clean_url(item['cover']),'status':'remote_only'}]
                output.append(row)
            # The CLI discards total/has_more: a short/empty page is NOT proof of full coverage.
            return output,page+1,False,{'scope':'own_published_videos','no_more_rows':not data,'coverage_limit':'provider_omits_total'}
        limit=int(cursor or size)
        if limit>1000:
            return [],cursor,False,{'scope':'own_published_content','no_more_rows':True,'coverage_limit':'adapter_cap_1000'}
        if platform == 'xiaohongshu':
            data=rows(self.runner.web(platform,['creator-notes','--limit',str(limit)],timeout=180))
            self.load_note_urls()
            if data and not ({str(item.get('id')) for item in data} & set(self.note_urls)):
                raise IntakeError('account_mismatch','Creator notes do not match the confirmed own public profile; no records retained from this page')
            for item in data:
                if not item.get('id'):continue
                row=record(platform,self.ident['id'],item['id'],item.get('title'),'',parse_date(item.get('date')),f"https://www.xiaohongshu.com/explore/{item['id']}",coverage='title_only')
                output.append(row)
            scope='own_creator_notes'
        else:
            data=rows(self.runner.web(platform,['videos','--limit',str(limit),'--status','published'],timeout=180))
            for item in data:
                status=item.get('status');state='published' if status in ('published',1) else 'unverified'
                # OpenCLI 2.1.0 intentionally formats this field in Asia/Tokyo; convert with
                # its actual source zone instead of relabeling those wall times Shanghai.
                row=record(platform,self.ident['id'],item.get('aweme_id'),text=item.get('title'),date=parse_date(item.get('create_time'),'Asia/Tokyo'),url=f"https://www.douyin.com/video/{item.get('aweme_id')}",kind='video',state=state,coverage='description_not_transcript')
                output.append(row)
            scope='own_published_works'
        return output,limit+size,False,{'scope':scope,'no_more_rows':len(data)<limit,'coverage_limit':'cumulative_window_not_server_cursor'}


def window(row, year, as_of, timezone):
    raw=row.get('published_at') or row.get('published_date')
    if not raw:return None
    try:
        date=dt.date.fromisoformat(raw) if len(raw)==10 else dt.datetime.fromisoformat(raw).astimezone(ZoneInfo(timezone)).date()
    except ValueError:return None
    return date.year==year and date<=dt.date.fromisoformat(as_of)


def same_content(a,b):
    return {k:v for k,v in a.items() if k!='collected_at'}=={k:v for k,v in b.items() if k!='collected_at'}


def collect(provider, ident, platform, config, state_dir, max_pages=10, size=20, restart=False, media=False, media_budget=25):
    private_dir(state_dir)
    checkpoint=load(state_dir/'checkpoint.json',{})
    expected={'platform':platform,'account':ident['id'],'year':config['year'],'as_of':config['as_of'],'timezone':config['timezone']}
    if checkpoint and checkpoint.get('binding')!=expected:
        raise IntakeError('changed_scope','Use a new workspace/run when account or annual window changes')
    records={r['id']:r for r in load(state_dir/'records.json',{'records':[]})['records']}
    unknown={r['id']:r for r in load(state_dir/'undated.json',{'records':[]})['records']}
    baseline=json.loads(json.dumps(records));visited=set()
    cursor=None if restart else checkpoint.get('cursor')
    exhausted=False if restart else checkpoint.get('exhausted',False)
    pages=int(checkpoint.get('pages',0));stats={'new':0,'updated':0,'reused':0,'outside_window':0}
    status='exhausted' if exhausted else 'partial';reason=checkpoint.get('reason','page_budget')
    enriched=set();media_attempted=0
    try:
        for _ in range(max_pages if not exhausted else 0):
            batch,next_cursor,done,detail=provider.page(cursor,size)
            pages+=1
            for row in batch:
                if row.get('account_id') != ident['id'] or row.get('platform')!=platform:
                    raise IntakeError('account_mismatch','Adapter returned content from a different account')
                in_window=window(row,config['year'],config['as_of'],config['timezone'])
                if in_window is False:stats['outside_window']+=1;continue
                if in_window is True:visited.add(row['id'])
                target=unknown if in_window is None else records
                old=target.get(row['id'])
                if old:
                    # Preserve previously fetched media rather than replacing it with remote placeholders.
                    for item in row.get('media',[]):
                        for previous in old.get('media',[]):
                            if previous.get('path') and (previous.get('index')==item.get('index') if 'index' in item else previous.get('url')==item.get('url')):
                                item.update(previous)
                if old and same_content(old,row):stats['reused']+=1;row=old
                elif old:stats['updated']+=1
                else:stats['new']+=1
                target[row['id']]=row
                (records if target is unknown else unknown).pop(row['id'],None)
            if hasattr(provider,'enrich'):
                selected=[r for r in records.values() if r['id'] not in enriched and r.get('text_coverage')=='title_only']
                provider.enrich(selected)
                enriched.update(r['id'] for r in selected)
            dates_in_batch=[r.get('published_at') or r.get('published_date') for r in batch]
            dated=[dt.datetime.fromisoformat(value).astimezone(ZoneInfo(config['timezone'])).date() if len(value)>10 else dt.date.fromisoformat(value) for value in dates_in_batch if value]
            boundary=bool(detail.get('newest_first') and dated and len(dated)==len(batch) and dated==sorted(dated,reverse=True) and max(dated)<dt.date(config['year'],1,1))
            repeated=next_cursor is not None and next_cursor==cursor
            cursor=next_cursor;exhausted=done or boundary
            reason='annual_boundary' if boundary else 'provider_exhausted' if done else ('cursor_stalled' if repeated else ('provider_window_limit' if detail.get('no_more_rows') else 'page_budget'))
            # Persist allowlisted rows before cursor. A crash may replay a page but cannot skip it.
            save(state_dir/'records.json',{'schema_version':1,'coverage':'partial','records':list(records.values())})
            save(state_dir/'undated.json',{'schema_version':1,'records':list(unknown.values())})
            checkpoint={'binding':expected,'cursor':cursor,'exhausted':exhausted,'pages':pages,'reason':reason,'updated_at':now()}
            save(state_dir/'checkpoint.json',checkpoint)
            if done or boundary:status='annual_boundary' if boundary else 'exhausted';break
            if repeated or detail.get('no_more_rows'):break
            time.sleep(0.3)
    except IntakeError as error:
        status=error.state;reason=str(error)
    # Detail enrichment may fail after a list page was acquired: retain filtered rows,
    # but leave its cursor unadvanced so the next run can safely replay it.
    save(state_dir/'records.json',{'schema_version':1,'coverage':'partial','records':list(records.values())})
    save(state_dir/'undated.json',{'schema_version':1,'records':list(unknown.values())})
    if media and platform=='wechat':
        private_dir(state_dir/'media')
        for row in records.values():
            for item in row.get('media',[]):
                if media_attempted>=media_budget:break
                if item.get('path') and (state_dir/item['path']).is_file():continue
                ext='.mp4' if item['kind']=='video' else '.jpg'
                rel='media/'+hashlib.sha256((row['id']+':'+str(item['index'])).encode()).hexdigest()[:28]+ext
                try:
                    media_attempted+=1
                    receipt=provider.media(row,item,state_dir/rel)
                    if not (state_dir/rel).is_file():raise IntakeError('media_missing','Provider did not write media')
                    mime=(receipt or {}).get('mediaType','').split(';')[0]
                    suffix={'image/png':'.png','image/webp':'.webp','image/jpeg':'.jpg','video/mp4':'.mp4'}.get(mime,ext)
                    if suffix!=ext:
                        new_rel=str(Path(rel).with_suffix(suffix));(state_dir/rel).rename(state_dir/new_rel);rel=new_rel
                    (state_dir/rel).chmod(0o600);item.update(path=rel,status='available')
                except IntakeError as error:item['status']=error.state
        save(state_dir/'records.json',{'schema_version':1,'coverage':'partial','records':list(records.values())})
    if media and hasattr(provider,'media_bundle'):
        for row in records.values():
            if media_attempted>=media_budget:break
            if any(m.get('status')=='available' and (state_dir/m.get('path','')).is_file() for m in row.get('media',[])):continue
            try:
                media_attempted+=1
                fetched=provider.media_bundle(row,state_dir)
                if fetched:row['media']=fetched
                else:row['media_state']='unavailable'
            except IntakeError as error:
                row['media_state']=error.state
                if error.state in ('needs_login','rate_limited'):break
        save(state_dir/'records.json',{'schema_version':1,'coverage':'partial','records':list(records.values())})
    stats.update(new=sum(key not in baseline for key in records),
                 updated=sum(key in baseline and not same_content(baseline[key],row) for key,row in records.items()),
                 reused=sum(key in visited and key in baseline and same_content(baseline[key],row) for key,row in records.items()))
    dates=sorted(r.get('published_at',r.get('published_date','')) for r in records.values())
    report={**expected,'status':status,'coverage':'visible_own_album' if platform=='wechat' else 'partial',
            'reason':reason,'records':len(records),'undated':len(unknown),'pages':pages,'stats':stats,
            'first_record':dates[0] if dates else None,'last_record':dates[-1] if dates else None,
            'text_coverage':sorted({r.get('text_coverage','unknown') for r in records.values()}),
            'media_attempted':media_attempted,'media_request_budget':media_budget,
            'media_failure_states':sorted({m.get('status') for r in records.values() for m in r.get('media',[]) if m.get('status') not in ('available','not_downloaded','remote_only')}),
            'media_available':sum(m.get('status')=='available' for r in records.values() for m in r.get('media',[])),
            'updated_at':now(),'complete_year_claim':False}
    save(state_dir/'report.json',report)
    return report


def export_records(workspace,config):
    selected=[];undated=[];reports=[]
    for platform,ident in config['accounts'].items():
        key=key_for(platform,ident['id']);root=workspace/'sources'/key
        reports.append(load(root/'report.json',{'platform':platform,'status':'not_collected'}))
        for filename,target in [('records.json',selected),('undated.json',undated)]:
            for original in load(root/filename,{'records':[]})['records']:
                row=dict(original)
                if row.get('account_id')!=ident['id'] or row.get('platform')!=platform:raise IntakeError('account_mismatch','Stored source does not match authorized account')
                row['media']=[]
                for media in original.get('media',[]):
                    item=dict(media)
                    if item.get('path'):
                        path=Path(item['path'])
                        if path.is_absolute() or '..' in path.parts:continue
                        item['path']=(Path('sources')/key/path).as_posix()
                    row['media'].append(item)
                target.append(row)
    data={'schema_version':1,'year':config['year'],'as_of':config['as_of'],'timezone':config['timezone'],
          'coverage':'partial','records':selected,'undated_candidates':undated,'source_reports':reports}
    save(workspace/'annual-records.json',data)
    return {'state':'exported','records':len(selected),'undated':len(undated),'file':str(workspace/'annual-records.json'),
            'media_root':str(workspace),'next':'Read actual records and selected media, build evidence and story candidates; this is not an issue draft.'}


def workspace_path(raw):
    path=raw.expanduser().resolve()
    skill=Path(__file__).resolve().parent.parent
    repo=skill.parent
    is_repository=(repo/'VERSION').is_file() and (repo/'tools'/'install.py').is_file()
    if path==skill or skill in path.parents or (is_repository and (path==repo or repo in path.parents)):
        raise IntakeError('unsafe_workspace','Choose a private workspace outside the skill/repository root')
    return path


def doctor(workspace, probe=True):
    runner=Runner(workspace)
    report={'python':sys.version.split()[0],'os':sys.platform,'node':None,'npm':bool(shutil.which('npm')),'providers':{}}
    if shutil.which('node'):
        try:report['node']=subprocess.check_output(['node','--version'],text=True,timeout=5).strip()
        except (OSError,subprocess.SubprocessError):pass
    for group in PACKAGES:
        try:
            exe=runner.executable(group)
            report['providers'][group]={'state':'installed_unverified','executable_name':Path(exe).name,'package':PACKAGES[group][0]}
        except IntakeError:report['providers'][group]={'state':'needs_setup','package':PACKAGES[group][0]}
    report['browser_bridge']={'state':'unprobed','extension_url':EXTENSION_URL}
    if probe:
        if report['providers']['wechat']['state'] != 'needs_setup':
            try:
                accounts=rows(runner.wx(['accounts','list'],timeout=10))
                report['providers']['wechat'].update(state='needs_account' if not accounts else 'profiles_available',
                    profiles=[{k:item.get(k) for k in ('id','alias','ownUsername','authenticated')} for item in accounts])
            except IntakeError as error:report['providers']['wechat']['state']=error.state
        if report['providers']['web']['state'] != 'needs_setup':
            try:
                health=runner.invoke('web',['doctor'],timeout=20)
                report['browser_bridge']['state']='connected_unverified' if health.get('extensionConnected') and health.get('connectivity',{}).get('ok') else 'needs_browser_bridge'
            except IntakeError as error:report['browser_bridge']['state']=error.state
    if probe and report['providers']['wechat']['state']!='needs_setup':
        try:
            addresses={item[4][0] for item in socket.getaddrinfo('mmsns.qpic.cn',443)}
            public=all(ipaddress.ip_address(value).is_global for value in addresses)
            report['wechat_media_network']={'state':'public_dns' if public else 'non_public_dns','host':'mmsns.qpic.cn',
                'next':None if public else 'Check VPN/fake-IP DNS routing for this CDN with the user; do not disable backend destination checks. Existing offline media remain usable.'}
        except OSError:report['wechat_media_network']={'state':'dns_unavailable'}
    report['probe_performed']=probe
    report['next']='Run setup for missing providers, then accounts/login and authorize. Presence is not authentication.'
    return report


def setup(workspace, group):
    if not shutil.which('node') or not shutil.which('npm'):
        raise IntakeError('needs_node','Install Node.js with npm first; no system packages were changed')
    version=subprocess.check_output(['node','--version'],text=True,timeout=5).strip().lstrip('v')
    parts=tuple(int(x) for x in version.split('.')[:3])
    if parts<PACKAGES[group][2]:raise IntakeError('needs_node','Node version too old for '+PACKAGES[group][0])
    destination=private_dir(workspace/'runtime'/group)
    env=os.environ.copy();env['npm_config_cache']=str(private_dir(workspace/'runtime'/'npm-cache'))
    result=subprocess.run([shutil.which('npm'),'install','--prefix',str(destination),'--no-audit','--no-fund',PACKAGES[group][0]],capture_output=True,text=True,timeout=240,env=env)
    if result.returncode:raise IntakeError('setup_failed','Package installation failed; no raw installer log was saved')
    return {'state':'installed_unverified','package':PACKAGES[group][0],'next':'wechat: login/profile; web: install browser bridge once, then login','extension_url':EXTENSION_URL if group=='web' else None}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workspace',type=Path,required=True,help='Private run directory; never a public repository')
    sub=p.add_subparsers(dest='command',required=True)
    dr=sub.add_parser('doctor');dr.add_argument('--offline',action='store_true',help='Detect executables without contacting local providers')
    init=sub.add_parser('init');init.add_argument('--year',type=int,required=True);init.add_argument('--as-of',required=True);init.add_argument('--timezone',required=True)
    st=sub.add_parser('setup');st.add_argument('provider',choices=PACKAGES)
    sub.add_parser('accounts')
    sub.add_parser('start')
    sub.add_parser('stop')
    who=sub.add_parser('whoami');who.add_argument('platform',choices=PLATFORMS);who.add_argument('--profile')
    login=sub.add_parser('login');login.add_argument('platform',choices=PLATFORMS);login.add_argument('--profile');login.add_argument('--new-profile',action='store_true')
    auth=sub.add_parser('authorize');auth.add_argument('platform',choices=PLATFORMS);auth.add_argument('--profile');auth.add_argument('--own-profile-url',help='Optional confirmed own Xiaohongshu profile, to retrieve matching notes in full');auth.add_argument('--confirmed-owner',action='store_true',required=True)
    co=sub.add_parser('collect');co.add_argument('platform',choices=PLATFORMS);co.add_argument('--pages',type=int,default=10);co.add_argument('--page-size',type=int,default=20);co.add_argument('--restart',action='store_true');co.add_argument('--media',action='store_true');co.add_argument('--media-budget',type=int,default=25,help='Maximum media requests this run; repeat to resume')
    sub.add_parser('status')
    sub.add_parser('export')
    a=p.parse_args()
    try:
        workspace=workspace_path(a.workspace);runner=Runner(workspace)
        if a.command=='doctor':result=doctor(workspace,not a.offline)
        elif a.command=='init':
            if dt.date.fromisoformat(a.as_of).year!=a.year:raise IntakeError('invalid_window','as-of must belong to year')
            ZoneInfo(a.timezone)
            if (workspace/'config.json').exists():raise IntakeError('exists','Workspace already initialized; retain it or use a new one')
            save(workspace/'config.json',{'year':a.year,'as_of':a.as_of,'timezone':a.timezone,'accounts':{}})
            result={'state':'initialized','next':'Check doctor, connect providers, verify identity, then authorize'}
        elif a.command=='setup':result=setup(workspace,a.provider)
        elif a.command in ('start','stop'):
            if not (workspace/'runtime'/'.wx-isolated').exists():raise IntakeError('not_owned','This workspace does not own an isolated daemon; shared daemons are never stopped')
            runner.wx(['daemon',a.command])
            result={'state':'daemon_'+('started' if a.command=='start' else 'stopped'),'login_preserved':True}
        elif a.command=='accounts':
            data=rows(runner.wx(['accounts','list']))
            result={'accounts':[{k:r.get(k) for k in ('id','alias','ownUsername','authenticated')} for r in data]}
        elif a.command=='whoami':result={'state':'identity_verified','identity':identity(runner,a.platform,a.profile)}
        elif a.command=='login':
            if a.platform=='wechat':
                if not a.profile and not a.new_profile:raise IntakeError('needs_account','Choose --profile, or --new-profile for a separate third-party client profile')
                if a.new_profile:
                    # Never attach or modify the official app's files.
                    private_dir(workspace/'runtime')
                    (workspace/'runtime'/'.wx-isolated').touch(mode=0o600)
                    runner.wx(['daemon','start'],interactive=True)
                    data=runner.wx(['accounts','create','--alias','annual-'+str(int(time.time()))])
                    profile=data.get('id')
                    if not profile:raise IntakeError('invalid_response','New profile returned no id')
                else:profile=a.profile
                qr=workspace/'runtime'/('wechat-login-'+str(int(time.time()))+'.png')
                print(json.dumps({'state':'needs_phone_approval','profile':profile,'qr_path':str(qr),'note':'A separate Agent WeChat login; may affect other desktop sign-ins. Do not attach official profile files.'}),flush=True)
                runner.wx(['auth','login','--timeout','150','--qr-refresh','manual','--max-refreshes','0','--qr-output',str(qr)],profile,interactive=True,timeout=180)
                result={'state':'login_finished','identity':identity(runner,'wechat',profile),'next':'Confirm this is the owner before authorize'}
            else:
                runner.web(a.platform,['login','--timeout','120'],interactive=True,timeout=150)
                result={'state':'login_finished','identity':identity(runner,a.platform),'next':'Confirm this is the owner before authorize'}
        elif a.command=='authorize':
            config=load(workspace/'config.json')
            if not config:raise IntakeError('needs_init','Run init first')
            ident=identity(runner,a.platform,a.profile)
            if a.platform=='xiaohongshu' and not a.own_profile_url:
                a.own_profile_url=discover_xhs_profile(runner)
            if a.own_profile_url:
                url=urlsplit(a.own_profile_url)
                if a.platform!='xiaohongshu' or url.scheme!='https' or url.hostname!='www.xiaohongshu.com' or not re.fullmatch(r'/user/profile/[A-Za-z0-9_-]+/?',url.path):
                    raise IntakeError('invalid_profile_url','Use the confirmed own Xiaohongshu /user/profile/ URL')
                ident['own_profile_url']=clean_url(a.own_profile_url)
                ident['session_identity']=ident['id']
                ident['id']=safe_id(url.path.rstrip('/').split('/')[-1])
                ident['proof']='self_endpoint_owner_profile_overlap_checked_on_collect'
            config['accounts'][a.platform]=ident;save(workspace/'config.json',config)
            result={'state':'authorized','identity':ident,'scope':'own_published_content_only'}
        elif a.command=='collect':
            config=load(workspace/'config.json')
            if not config or a.platform not in config['accounts']:raise IntakeError('needs_authorization','Connect and confirm the owner first')
            ident=config['accounts'][a.platform];current=identity(runner,a.platform,ident.get('profile'))
            if current['id']!=ident.get('session_identity',ident['id']):raise IntakeError('account_mismatch','Current login changed; nothing was collected')
            if not 1<=a.media_budget<=1000:raise IntakeError('invalid_budget','media-budget must be 1..1000')
            if not 1<=a.pages<=100 or not 1<=a.page_size<=50:raise IntakeError('invalid_budget','pages 1..100; page-size 1..50')
            if a.platform in ('xiaohongshu','douyin') and (a.pages*a.page_size)>1000:raise IntakeError('invalid_budget','Cumulative web window must not exceed 1000')
            provider=WeChatProvider(runner,ident) if a.platform=='wechat' else WebProvider(runner,a.platform,ident)
            with run_lock(workspace):
                result=collect(provider,ident,a.platform,config,workspace/'sources'/key_for(a.platform,ident['id']),a.pages,a.page_size,a.restart,a.media,a.media_budget)
        elif a.command=='export':
            config=load(workspace/'config.json')
            if not config:raise IntakeError('needs_init','Run init first')
            with run_lock(workspace):result=export_records(workspace,config)
        else:
            result={'sources':[load(f) for f in sorted((workspace/'sources').glob('*/report.json'))]}
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (IntakeError,ValueError,OSError,subprocess.SubprocessError) as error:
        print(json.dumps({'state':getattr(error,'state','environment_error'),'message':str(error) if isinstance(error,IntakeError) else 'Invalid configuration or environment; no raw private logs emitted'},ensure_ascii=False))
        raise SystemExit(2)

if __name__=='__main__':main()
