#!/usr/bin/env python3
"""Normalize selected social records; no network, login, or native-export auto-detection."""
import argparse,datetime as dt,json
from pathlib import Path
from urllib.parse import urlsplit,urlunsplit,parse_qs,urlencode
from zoneinfo import ZoneInfo

def identity(r):
    return (str(r.get('platform','')),str(r.get('account_id','')),str(r.get('id','')))

def public_url(value):
    try:
        u=urlsplit(str(value or ''))
        if u.scheme!='https' or not u.hostname or u.username or u.password:return ''
        # Keep the YouTube content identifier, never arbitrary auth/tracking query strings.
        q=parse_qs(u.query);query=urlencode({'v':q['v'][0]}) if u.hostname in ('youtube.com','www.youtube.com') and q.get('v') else ''
        return urlunsplit((u.scheme,u.netloc,u.path,query,''))
    except ValueError:return ''

def normalize(data,accounts,year,as_of,tz_name,media_root=None,previous=None):
    tz=ZoneInfo(tz_name);cutoff=dt.date.fromisoformat(as_of)
    if cutoff.year!=year:raise ValueError('as_of must belong to year')
    if data.get('schema_version')!=1 or not isinstance(data.get('records'),list):raise ValueError('expected social-records schema_version 1')
    seen={};stats={'excluded_account':0,'outside_window':0,'duplicates':0};candidates={}
    for r in data['records']:
        key=identity(r)
        if not all(key):raise ValueError('platform, account_id and id are required')
        if (key[0],key[1]) not in accounts:stats['excluded_account']+=1;continue
        out={k:str(r.get(k,'') or '') for k in ('platform','account_id','id','kind','authorship','state','title','text')}
        out['source_url']=public_url(r.get('source_url'));date=None
        raw=r.get('published_at');day=r.get('published_date')
        if raw:
            try:
                t=dt.datetime.fromisoformat(str(raw).replace('Z','+00:00'))
                if t.tzinfo is not None:
                    out['source_published_at']=str(raw);out['published_at']=t.astimezone(tz).isoformat();out['date_precision']='datetime';date=t.astimezone(tz).date()
            except ValueError:pass
        elif day:
            try:
                date=dt.date.fromisoformat(str(day));out['published_date']=str(day);out['date_precision']='day'
            except ValueError:pass
        if date and (date.year!=year or date>cutoff):stats['outside_window']+=1;continue
        out['media']=[]
        for m in r.get('media',[]):
            rel=Path(str(m.get('path','')))
            if not str(m.get('path','')) or rel.is_absolute() or '..' in rel.parts:continue
            item={'kind':str(m.get('kind','unknown')),'path':rel.as_posix(),'status':'unverified'}
            if media_root:
                root=media_root.resolve();file=root/rel
                if file.is_symlink() or any(x.is_symlink() for x in list(file.parents) if x!=root and root in x.parents):continue
                if not file.resolve().is_relative_to(root):continue
                item['status']='available' if file.is_file() else 'missing'
            out['media'].append(item)
        if not date:out['date_precision']='unknown';out['raw_date']=str(raw or day or '')
        target=seen if date else candidates
        if key in seen or key in candidates:
            old=seen.get(key,candidates.get(key))
            if old!=out:raise ValueError('conflicting duplicate: '+':'.join(key))
            stats['duplicates']+=1;continue
        target[key]=out
    rows=list(seen.values());old={identity(r):r for r in (previous or {}).get('records',[])}
    stats.update(new=sum(identity(r) not in old for r in rows),updated=sum(identity(r) in old and old[identity(r)]!=r for r in rows),reused=sum(old.get(identity(r))==r for r in rows))
    return {'schema_version':1,'year':year,'as_of':as_of,'timezone':tz_name,'coverage':str(data.get('coverage','unknown')),'records':rows,'undated_candidates':list(candidates.values()),'stats':stats}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('--account',action='append',required=True);p.add_argument('--year',type=int,required=True);p.add_argument('--as-of',required=True);p.add_argument('--timezone',required=True);p.add_argument('--media-root',type=Path);p.add_argument('--previous',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('output exists')
    accounts=set()
    for s in a.account:
        parts=s.split(':',1)
        if len(parts)!=2 or not all(parts):p.error('--account must be platform:account_id')
        accounts.add(tuple(parts))
    d=normalize(json.loads(a.input.read_text()),accounts,a.year,a.as_of,a.timezone,a.media_root,json.loads(a.previous.read_text()) if a.previous else None)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x') as f:json.dump(d,f,ensure_ascii=False,indent=2)
    a.output.chmod(0o600);print(json.dumps({'records':len(d['records']),'undated_candidates':len(d['undated_candidates']),'stats':d['stats']},ensure_ascii=False))
if __name__=='__main__':main()
