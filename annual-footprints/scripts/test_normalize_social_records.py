import copy,importlib.util,tempfile,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('normalize',Path(__file__).with_name('normalize_social_records.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Tests(unittest.TestCase):
 def row(self,**kw):return dict(platform='douyin',account_id='owner',id='1',text='Hello 世界',published_at='2026-01-01T00:30:00+09:00',**kw)
 def run_data(self,rows,**kw):return m.normalize({'schema_version':1,'coverage':'fixture','records':rows},{('douyin','owner')},2026,'2026-12-09','Asia/Tokyo',**kw)
 def test_account_cutoff_and_timezone(self):
  a=self.row();other=copy.deepcopy(a);other['account_id']='other';future=copy.deepcopy(a);future['id']='future';future['published_at']='2026-12-10T01:00:00+09:00'
  out=self.run_data([a,other,future]);self.assertEqual(len(out['records']),1)
  # The same instant belongs to the prior year in Phoenix.
  out=m.normalize({'schema_version':1,'records':[a]},{('douyin','owner')},2026,'2026-12-09','America/Phoenix');self.assertEqual(out['stats']['outside_window'],1)
 def test_unknown_dates_duplicate_and_conflict(self):
  a=self.row();a['published_at']='March 3';out=self.run_data([a,a]);self.assertEqual(len(out['undated_candidates']),1);self.assertEqual(out['stats']['duplicates'],1)
  b=copy.deepcopy(a);b['text']='changed'
  with self.assertRaises(ValueError):self.run_data([a,b])
 def test_incremental_and_whitelist(self):
  a=self.row();a.update(cookie='SECRET',comments=['SECRET'],source_url='https://example.com/post?token=SECRET')
  out=self.run_data([a]);self.assertNotIn('SECRET',str(out));self.assertEqual(self.run_data([a],previous=out)['stats']['reused'],1)
  a['text']='Edited';self.assertEqual(self.run_data([a],previous=out)['stats']['updated'],1)
 def test_media_boundary(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t)/'media';root.mkdir();(root/'ok.jpg').write_bytes(b'fixture');outside=Path(t)/'outside.jpg';outside.write_bytes(b'fixture');(root/'link.jpg').symlink_to(outside)
   a=self.row(media=[{'path':'ok.jpg'},{'path':'../outside.jpg'},{'path':'link.jpg'}]);out=self.run_data([a],media_root=root)
   self.assertEqual(out['records'][0]['media'],[{'kind':'unknown','path':'ok.jpg','status':'available'}])
 def test_extensible_platforms_and_day_precision(self):
  rows=[];accounts=set()
  for platform in ['wechat','douyin','xiaohongshu','bilibili','custom_source']:
   accounts.add((platform,'owner'));rows.append({'platform':platform,'account_id':'owner','id':'1','published_date':'2026-06-01','text':'日常 / Everyday'})
  out=m.normalize({'schema_version':1,'records':rows},accounts,2026,'2026-12-09','Europe/London');self.assertEqual(len(out['records']),5);self.assertTrue(all(r['date_precision']=='day' for r in out['records']))
if __name__=='__main__':unittest.main(verbosity=2)
