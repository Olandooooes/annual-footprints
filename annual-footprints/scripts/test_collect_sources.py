"""Behavioral tests for owner scoping, real provider contracts and resumable intake."""
import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import collect_sources as c


class FakeRunner:
    def __init__(self, answers): self.answers=list(answers);self.calls=[]
    def wx(self,args,account=None,**kwargs):
        self.calls.append(('wx',args,account));return self.answers.pop(0)
    def invoke(self,group,args,**kwargs):
        self.calls.append((group,args));answer=self.answers.pop(0)
        if isinstance(answer,Exception):raise answer
        return answer
    def web(self,platform,args,**kwargs):
        self.calls.append((platform,args));answer=self.answers.pop(0)
        if isinstance(answer,Exception):raise answer
        return answer


class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.path=Path(self.temp.name)/'source'
        self.ident={'id':'own','profile':'account','name':'Fictional owner'}
        self.config={'year':2026,'as_of':'2026-12-09','timezone':'Asia/Shanghai'}
    def tearDown(self):self.temp.cleanup()
    def row(self,content_id='a',date='2026-07-03T12:00:00+08:00',**kwargs):
        return c.record('wechat','own',content_id,text='Synthetic own post',date=date,**kwargs)
    def collect(self,provider,**kwargs):
        with patch.object(c.time,'sleep'):
            return c.collect(provider,self.ident,'wechat',self.config,self.path,**kwargs)
    def test_wechat_forces_self_album_and_discards_other_people_and_interactions(self):
        runner=FakeRunner([{'items':[{'id':'a','author':'own','text':'own','createdAt':1783051200,'comments':[{'text':'PRIVATE COMMENT'}],'likes':['PRIVATE LIKE'],'media':[{'index':0,'kind':'image'}]}, {'id':'b','author':'other','text':'PRIVATE OTHER'}],'next':'older'}])
        provider=c.WeChatProvider(runner,self.ident);records,cursor,done,_=provider.page(None,20)
        self.assertEqual(cursor,'older');self.assertFalse(done)
        self.assertEqual(len(records),1);self.assertEqual(records[0]['text'],'own')
        self.assertNotIn('PRIVATE',json.dumps(records));self.assertIn('--author',runner.calls[0][1]);self.assertIn('own',runner.calls[0][1])
    def test_resume_after_failure_replays_failed_page_and_preserves_new_posts(self):
        class Provider:
            def __init__(self):self.calls=[]
            def page(inner,cursor,size):
                inner.calls.append(cursor)
                if cursor is None:return [self.row()], 'next',False,{}
                raise c.IntakeError('needs_login','Expired')
        provider=Provider();report=self.collect(provider,max_pages=2)
        self.assertEqual(report['status'],'needs_login');self.assertEqual(report['records'],1)
        self.assertEqual(c.load(self.path/'checkpoint.json')['cursor'],'next')
        class Recovery:
            def page(inner,cursor,size):
                self.assertEqual(cursor,'next');return [self.row('b')],None,True,{}
        report=self.collect(Recovery());self.assertEqual(report['records'],2)
        self.assertFalse(report['complete_year_claim'])
    def test_filters_window_keeps_undated_candidates(self):
        class Provider:
            def page(inner,cursor,size):return [self.row(),self.row('old','2025-01-01'),self.row('future','2026-12-31'),self.row('unknown',None)],None,True,{}
        result=self.collect(Provider());self.assertEqual(result['records'],1);self.assertEqual(result['undated'],1)
    def test_account_switch_is_rejected(self):
        runner=FakeRunner([{'id':'account','authenticated':True,'ownUsername':'someone_else'}])
        self.assertNotEqual(c.identity(runner,'wechat','account')['id'],self.ident['id'])
        class Provider:
            def page(inner,cursor,size):return [c.record('wechat','other','a')],None,True,{}
        result=self.collect(Provider());self.assertEqual(result['status'],'account_mismatch');self.assertEqual(result['records'],0)
    def test_repeated_cursor_does_not_loop_forever(self):
        class Provider:
            def page(inner,cursor,size):return [self.row()],'same',False,{}
        result=self.collect(Provider(),max_pages=10);self.assertEqual(result['pages'],2);self.assertEqual(result['reason'],'cursor_stalled')
    def test_short_web_list_never_claims_full_year(self):
        runner=FakeRunner([[{'bvid':'BVtest','title':'Synthetic','date':'2026-07-03','cover':'https://i0.hdslb.com/test.jpg?token=PRIVATE'}]])
        rows,cursor,done,detail=c.WebProvider(runner,'bilibili',{'id':'123'}).page(None,20)
        self.assertFalse(done);self.assertEqual(cursor,2)
        self.assertEqual(rows[0]['media'][0]['url'],'https://i0.hdslb.com/test.jpg')
        self.assertEqual(rows[0]['text_coverage'],'description_not_transcript')
    def test_xhs_detail_only_enriches_self_creator_ids_and_never_persists_tokens(self):
        runner=FakeRunner([[{'id':'ownnote','url':'https://www.xiaohongshu.com/explore/ownnote?xsec_token=SECRET'},{'id':'othernote','url':'https://www.xiaohongshu.com/explore/othernote?xsec_token=OTHER'}],[{'field':'content','value':'Synthetic full body'}]])
        provider=c.WebProvider(runner,'xiaohongshu',{'id':'creator-self','own_profile_url':'https://www.xiaohongshu.com/user/profile/self'})
        own=[c.record('xiaohongshu','creator-self','ownnote',coverage='title_only')];provider.enrich(own)
        self.assertEqual(own[0]['text'],'Synthetic full body');self.assertEqual(len(runner.calls),2)
        self.assertNotIn('SECRET',json.dumps(own));self.assertNotIn('othernote',json.dumps(own))
    def test_pinned_douyin_time_zone_is_converted_not_relabelled(self):
        runner=FakeRunner([[{'aweme_id':'1','title':'Synthetic','create_time':'2026/1/1 00:30:00','status':'published'}]])
        records,_,_,_=c.WebProvider(runner,'douyin',{'id':'123'}).page(None,20)
        self.assertFalse(c.window(records[0],2026,'2026-12-09','Asia/Shanghai'))
    def test_scope_change_requires_new_run(self):
        class Provider:
            def page(inner,cursor,size):return [self.row()],None,True,{}
        self.collect(Provider());self.config['year']=2025;self.config['as_of']='2025-12-09'
        with self.assertRaises(c.IntakeError):self.collect(Provider())
    def test_refresh_updates_without_deleting_older_archive(self):
        class Provider:
            def page(inner,cursor,size):return [self.row(),self.row('old')],None,True,{}
        self.collect(Provider())
        class Changed:
            def page(inner,cursor,size):
                value=self.row();value['text']='Changed synthetic text';return [value],None,True,{}
        report=self.collect(Changed(),restart=True)
        self.assertEqual(report['records'],2);self.assertEqual(report['stats']['updated'],1)
    def test_urls_strip_auth_and_reject_credentials(self):
        self.assertEqual(c.clean_url('https://example.com/path?cookie=PRIVATE#fragment'),'https://example.com/path')
        self.assertEqual(c.clean_url('https://user:secret@example.com/'),'')
    def test_xhs_same_name_account_switch_fails_content_overlap(self):
        runner=FakeRunner([[{'id':'other-account-note','title':'Do not collect'}],[{'id':'own-note','url':'https://www.xiaohongshu.com/explore/own-note?xsec_token=SECRET'}]])
        provider=c.WebProvider(runner,'xiaohongshu',{'id':'own','own_profile_url':'https://www.xiaohongshu.com/user/profile/own'})
        with self.assertRaises(c.IntakeError) as error:provider.page(None,20)
        self.assertEqual(error.exception.state,'account_mismatch')
    def test_enrichment_failure_preserves_filtered_list_but_does_not_skip_cursor(self):
        class Provider:
            def page(inner,cursor,size):return [self.row()], 'next',False,{}
            def enrich(inner,records):raise c.IntakeError('needs_login','Expired while reading detail')
        report=self.collect(Provider())
        self.assertEqual(report['status'],'needs_login');self.assertEqual(report['records'],1)
        self.assertFalse((self.path/'checkpoint.json').exists())
        self.assertEqual(len(c.load(self.path/'records.json')['records']),1)
    def test_export_keeps_media_root_and_account_scope(self):
        key=c.key_for('wechat','own');root=self.path/'sources'/key
        value=self.row();value['media']=[{'kind':'image','path':'media/photo.jpg','status':'available'}]
        c.save(root/'records.json',{'records':[value]})
        result=c.export_records(self.path,{**self.config,'accounts':{'wechat':self.ident}})
        self.assertEqual(result['records'],1)
        bundle=c.load(self.path/'annual-records.json')
        self.assertEqual(bundle['records'][0]['media'][0]['path'],'sources/'+key+'/media/photo.jpg')
    def test_workspace_lock_does_not_allow_parallel_writers(self):
        with c.run_lock(self.path):
            with self.assertRaises(c.IntakeError):
                with c.run_lock(self.path):pass
        self.assertFalse((self.path/'.collection-lock').exists())
    def test_false_logged_in_flag_is_not_identity(self):
        with self.assertRaises(c.IntakeError):c.identity(FakeRunner([{'logged_in':False,'id':'123'}]),'bilibili')
    def test_public_repository_is_not_private_workspace(self):
        root=Path(c.__file__).resolve().parent.parent.parent
        if (root/'VERSION').is_file():
            with self.assertRaises(c.IntakeError):c.workspace_path(root/'private-materials')
        self.assertEqual(c.workspace_path(self.path),self.path.resolve())
    def test_newest_first_own_album_stops_at_validated_annual_boundary(self):
        class Provider:
            def page(inner,cursor,size):return [self.row('old','2025-12-01T10:00:00+08:00')],'older',False,{'newest_first':True}
        report=self.collect(Provider(),max_pages=20)
        self.assertEqual(report['pages'],1);self.assertEqual(report['reason'],'annual_boundary')
        self.assertEqual(report['records'],0);self.assertFalse(report['complete_year_claim'])
    def test_media_budget_can_resume_without_redownloading(self):
        class Provider:
            def page(inner,cursor,size):
                row=self.row();row['media']=[{'kind':'image','index':n,'status':'not_downloaded'} for n in range(3)]
                return [row],None,True,{}
            def media(inner,row,item,destination):
                destination.write_bytes(b'synthetic image');return {'mediaType':'image/png'}
        first=self.collect(Provider(),media=True,media_budget=1)
        self.assertEqual(first['media_available'],1);self.assertEqual(first['media_attempted'],1)
        second=self.collect(Provider(),media=True,media_budget=1)
        self.assertEqual(second['media_available'],2)
    def test_discovery_deduplicates_repeated_own_navigation(self):
        class Runner:
            def __init__(self):self.closed=False
            def invoke(inner,group,args,**kwargs):
                if args[1]=='eval':return ['https://www.xiaohongshu.com/user/profile/self?tracking=strip']*4
                if args[1]=='close':inner.closed=True
                return {}
        runner=Runner();self.assertEqual(c.discover_xhs_profile(runner),'https://www.xiaohongshu.com/user/profile/self');self.assertTrue(runner.closed)
    def test_discovery_never_guesses_between_distinct_accounts(self):
        class Runner:
            def __init__(self):self.closed=False
            def invoke(inner,group,args,**kwargs):
                if args[1]=='eval':return ['https://www.xiaohongshu.com/user/profile/a','https://www.xiaohongshu.com/user/profile/b']
                if args[1]=='close':inner.closed=True
                return {}
        runner=Runner()
        with self.assertRaises(c.IntakeError) as error:c.discover_xhs_profile(runner)
        self.assertEqual(error.exception.state,'ambiguous_account');self.assertTrue(runner.closed)
    def test_discovery_rejects_wrong_host_and_releases_lease(self):
        class Runner:
            def __init__(self):self.closed=False
            def invoke(inner,group,args,**kwargs):
                if args[1]=='eval':return ['https://example.com/user/profile/self']
                if args[1]=='close':inner.closed=True
                return {}
        runner=Runner()
        with self.assertRaises(c.IntakeError):c.discover_xhs_profile(runner)
        self.assertTrue(runner.closed)
    def test_missing_metrics_does_not_discard_visible_own_note_body(self):
        runner=FakeRunner([[{'id':'ownnote','url':'https://www.xiaohongshu.com/explore/ownnote?xsec_token=SECRET'}],c.IntakeError('metrics_unavailable','Counts not loaded'),{}, {'id':'ownnote','text':'Visible own text'},{}])
        provider=c.WebProvider(runner,'xiaohongshu',{'id':'self','own_profile_url':'https://www.xiaohongshu.com/user/profile/self'})
        records=[c.record('xiaohongshu','self','ownnote',coverage='title_only')]
        provider.enrich(records)
        self.assertEqual(records[0]['text'],'Visible own text');self.assertEqual(records[0]['text_coverage'],'body')
        self.assertNotIn('SECRET',json.dumps(records));self.assertEqual(runner.calls[-1][1][1],'close')
    def test_note_fallback_rejects_a_different_post_and_closes_session(self):
        runner=FakeRunner([{}, {'id':'other','text':'Foreign text'},{}])
        with self.assertRaises(c.IntakeError):c.read_xhs_note_body(runner,'https://www.xiaohongshu.com/explore/own','own')
        self.assertEqual(runner.calls[-1][1][1],'close')
    def test_security_block_is_not_a_metrics_failure(self):
        self.assertEqual(c.classify('COUNTS_NOT_LOADED'),'metrics_unavailable')
        self.assertEqual(c.classify('SECURITY_BLOCK'),'rate_limited')
    def test_unchanged_enrichment_is_reused_after_refresh(self):
        class Provider:
            def page(inner,cursor,size):return [self.row()],None,True,{}
            def enrich(inner,records):
                for row in records:row.update(text='Same enriched text',text_coverage='body')
        self.collect(Provider())
        report=self.collect(Provider(),restart=True)
        self.assertEqual(report['stats']['updated'],0);self.assertEqual(report['stats']['reused'],1)
    def test_private_file_permissions(self):
        c.save(self.path/'data.json',{'safe':True})
        if c.os.name!='nt':self.assertEqual((self.path/'data.json').stat().st_mode & 0o777,0o600)

if __name__=='__main__':unittest.main()
