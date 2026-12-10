"""End-to-end subprocess protocol test with fictional local provider executables."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent.parent
SCRIPT=ROOT/'annual-footprints/scripts/collect_sources.py'

@unittest.skipIf(os.name=='nt','Fixture executables use POSIX shebangs; production resolves .cmd on Windows')
class CollectorCLI(unittest.TestCase):
    def test_four_connected_sources_to_private_annual_bundle(self):
        with tempfile.TemporaryDirectory(prefix='annual-cli-fixture-') as temp:
            workspace=Path(temp)/'private'
            fake='''import json,sys
args=sys.argv[1:]
def emit(value):print(json.dumps({'ok':True,'data':value}))
if 'accounts' in args:
 emit({'id':'profile','ownUsername':'wxself','authenticated':True});sys.exit()
if 'moments' in args:
 emit({'items':[{'id':'101','author':'wxself','createdAt':1770000000,'text':'Synthetic walk with friends','comments':[{'text':'DO NOT RETAIN'}]}],'next':None});sys.exit()
site,command=args[:2]
if site=='browser':
 emit(['https://www.xiaohongshu.com/user/profile/self']*4 if command=='eval' else {});sys.exit()
if command=='whoami':
 emit({'logged_in':True,'username':'Fictional owner',**({} if site=='xiaohongshu' else {'id':'123'})});sys.exit()
if command=='creator-notes':emit([{'id':'note1','title':'Synthetic note','date':'2026年02月03日 12:00'}])
elif command=='user':emit([{'id':'note1','url':'https://www.xiaohongshu.com/explore/note1?xsec_token=EPHEMERAL'}])
elif command=='note':emit([{'field':'content','value':'Synthetic complete note body'}])
elif command=='videos':emit([{'aweme_id':'201','title':'Synthetic project description','status':'published','create_time':'2026/2/3 12:00:00'}])
elif command=='user-videos':emit([] if args[args.index('--page')+1]=='2' else [{'bvid':'BVsynthetic','title':'Synthetic video','desc':'Synthetic description','created_ts':1770000000,'url':'https://www.bilibili.com/video/BVsynthetic'}])
else:sys.exit(1)
'''
            for group,name in [('wechat','wx'),('web','opencli')]:
                path=workspace/'runtime'/group/'node_modules/.bin'/name
                path.parent.mkdir(parents=True)
                path.write_text('#!'+sys.executable+'\n'+fake);path.chmod(0o700)
            def run(*args,expected=0):
                result=subprocess.run([sys.executable,str(SCRIPT),'--workspace',str(workspace),*args],capture_output=True,text=True,cwd=temp)
                self.assertEqual(result.returncode,expected,result.stderr+result.stdout)
                return json.loads(result.stdout)
            run('init','--year','2026','--as-of','2026-12-09','--timezone','Asia/Shanghai')
            for platform in ['wechat','xiaohongshu','douyin','bilibili']:
                options=['--profile','profile'] if platform=='wechat' else []
                run('authorize',platform,*options,'--confirmed-owner')
                report=run('collect',platform,'--pages','2','--page-size','20')
                self.assertEqual(report['records'],1)
                self.assertFalse(report['complete_year_claim'])
            result=run('export');self.assertEqual(result['records'],4)
            document=(workspace/'annual-records.json').read_text()
            self.assertNotIn('EPHEMERAL',document);self.assertNotIn('DO NOT RETAIN',document)
            self.assertIn('Synthetic complete note body',document)
            self.assertEqual(len(run('status')['sources']),4)

if __name__=='__main__':unittest.main()
