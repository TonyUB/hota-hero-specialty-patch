"""离线验证编号、数据、并发、版本和外部投稿。不会连接 GitHub。"""
from pathlib import Path
import sys, unittest, tempfile, io
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import exchange as c
import changes, remote as gh, eh, hero, test_hero

def project(key='alice/my-unit',channel='gao',kind='hero'):
    return dict(key=key,base=c.BASE,kind=kind,channel=channel,version=1)

def request(p,b=None,lab=True):
    return dict(action='reserve' if b is None else 'submit',project=p,candidate=b,preferred=None,sandbox=lab)

def proposal():
    obj,_=changes.demo()
    obj['rules'][0]['event']='preview_count'
    return obj

class Flow(unittest.TestCase):
    def setUp(self):
        self.p=project()
        self.r,self.e=c.allocate(c.empty(),self.p,247,1)
        self.l=c.lock(self.p,self.e)
        self.b=c.build(self.p,self.l,{'sandbox':'slot-probe-v1'},{},True)
        self.saved=c.candidate(self.r,self.b,2,True)
    def test_boundaries(self):
        for n in [0,1,214,215,228,229,246,255,256,True]:
            with self.assertRaises(ValueError): c.allocate(c.empty(),self.p,n,0)
        for name in ['alice/../file','Alice/unit','aux/my-game','alice/com9','alice/nul','a/cc\\out']:
            with self.assertRaises(ValueError): c.ident(name)
        for field,value in [('base','0'*64),('channel','core'),('version',True)]:
            with self.assertRaises(ValueError): c.project({**self.p,field:value})
        with self.assertRaises(ValueError): c.parse(b'{"x":0,"x":1}')
    def test_expiry(self):
        reg,e=c.allocate(self.r,project('bob/hero','lb'),247,self.e['expires'])
        self.assertEqual(e['slot'],247)
        with self.assertRaises(ValueError): c.candidate(reg,self.b,self.e['expires'],True)
        self.assertIn(self.p['key'],c.active(self.saved,99999999))
    def test_pool(self):
        r=self.r
        for i in range(1,8):
            r,e=c.allocate(r,project(f'bob/slot{i}','lb'),247,2)
            self.assertEqual(e['slot'],247+i)
        with self.assertRaises(ValueError): c.allocate(r,project('bob/last'),None,3)
        r,e=c.allocate(r,project('bob/fix',kind='change'),None,3)
        self.assertIsNone(e['slot'])
        self.assertEqual(len(self.r['entries']),1)
    def test_authority(self):
        req=request(self.p,lab=False)
        r,e=gh.plan(c.empty(),req,'alice',False,1,777)
        self.assertEqual(r['entries'][self.p['key']]['owner_id'],777)
        self.assertEqual(gh.plan(r,req,'alice',False,2,777)[0],r)
        for user,uid in [('alice',778),('eve',777)]:
            with self.assertRaises(ValueError): gh.plan(r,req,user,False,3,uid)
        with self.assertRaises(ValueError): gh.plan(r,request({**self.p,'channel':'lb'},lab=False),'alice',False,3,777)
        with self.assertRaises(ValueError): gh.check_request(request(project('alice/other'),self.b),'alice',True)
    def test_release_drift(self):
        rel=dict(tag_name='epic-heroes-v1.04',assets=[dict(name='Epic_Heroes_V1.04.zip',digest='sha256:'+'0'*64)])
        with patch.object(gh,'api',return_value=rel), self.assertRaises(ValueError):
            gh.public_owner('alice',False)
        rel['assets'][0]['digest']='sha256:'+c.POLICY['published_zip_sha256']
        with patch.object(gh,'api',side_effect=[rel,{'login':'Alice','id':123}]):
            self.assertEqual(gh.public_owner('alice',False),123)
    def test_receipt_and_integrity(self):
        self.assertEqual(self.saved,c.candidate(self.saved,self.b,3,True))
        with self.assertRaises(ValueError): c.candidate(self.r,{**self.b,'receipt':{**self.l,'ticket':'0'*24}},2,True)
        for field,value in [('auto_install',True),('sandbox',False),('files',{'other.exe':'AAAA'}),('export',{})]:
            with self.assertRaises(ValueError): c.verify({**self.b,field:value},True)
        e=self.saved['entries'][self.p['key']]
        with self.assertRaises(ValueError): c.verify_remote(c.encode(self.b)+b' ',self.p['key'],e,True)
    def test_version_chain(self):
        e=self.saved['entries'][self.p['key']]
        p={**self.p,'version':2}
        b=c.build(p,c.lock(p,e),self.b['source'],{},True)
        newer=c.candidate(self.saved,b,3,True)
        self.assertEqual(newer['entries'][p['key']]['version'],2)
        with self.assertRaises(ValueError): c.candidate(newer,self.b,4,True)
        with self.assertRaises(ValueError): c.candidate(self.saved,{**b,'project':{**p,'version':3}},4,True)
    def test_hero_fixture_offline_only(self):
        obj,files=test_hero.fixture()
        x=hero.export(obj,files,247,allow_fixture=True)
        self.assertEqual(len(bytes.fromhex(x['record']['b_hex'])),92)
        self.assertIsNone(x['record']['i'][0])
        for mode in [False,True]:
            with self.assertRaises(ValueError): c.build(self.p,self.l,obj,files,mode)
    def test_lab(self):
        p=project(kind='change')
        _,e=c.allocate(c.empty(),p,None,0)
        with self.assertRaises(ValueError): c.build(p,c.lock(p,e),*changes.demo(),False)
        with self.assertRaises(ValueError): c.verify(self.b,False)
        with self.assertRaises(ValueError): c.build(self.p,self.l,self.b['source'],{},False)
    def test_resume(self):
        with tempfile.TemporaryDirectory() as d,redirect_stdout(io.StringIO()):
            folder=Path(d)/'new'
            eh.resume(folder,self.b,self.saved['entries'][self.p['key']],True)
            self.assertEqual(c.package(folder,True)['project']['version'],2)
            with self.assertRaises(ValueError): c.package(folder,False)
            (folder/'private.txt').write_text('x')
            with self.assertRaises(ValueError): c.package(folder,True)
            with self.assertRaises(FileExistsError): eh.resume(folder,self.b,self.saved['entries'][self.p['key']],True)
    def test_target_collision(self):
        p=project(kind='change')
        r,e=gh.plan(c.empty(),request(p,lab=False),'alice',False,1,777)
        b=c.build(p,c.lock(p,e),proposal(),{},False)
        r,e=gh.plan(r,request(p,b,False),'alice',False,2,777)
        other=project('bob/fix','lb','change')
        _,oe=c.allocate(r,other,None,3)
        b2=c.build(other,c.lock(other,oe),proposal(),{},False)
        with patch.object(gh,'read_candidate',return_value=b):
            with self.assertRaises(ValueError): gh.check_targets('x',r,request(other,b2,False),False)
            gh.check_targets('x',r,request(p,b,False),False)
    def test_channel_snapshot(self):
        with tempfile.TemporaryDirectory() as d,redirect_stdout(io.StringIO()), \
             patch.object(gh,'snapshot',return_value=('a'*40,self.saved)),patch.object(gh,'read_candidate',return_value=self.b):
            folder=Path(d)/'review'
            eh.pull(folder,'gao',True)
            index=c.read_json(folder,'index.json')
            self.assertEqual(list(index['modules']),[self.p['key']])
            self.assertEqual(c.read_json(folder,index['modules'][self.p['key']]['file']),self.b)
            with self.assertRaises(ValueError): eh.pull(folder,'lb',True)
            eh.pull(Path(d)/'lb','lb',True)
            self.assertEqual(c.read_json(Path(d)/'lb','index.json')['modules'],{})
    def test_bad_channel_snapshot(self):
        with tempfile.TemporaryDirectory() as d,patch.object(gh,'snapshot',return_value=('a'*40,self.saved)), \
             patch.object(gh,'read_candidate',return_value={}):
            folder=Path(d)/'review'
            with self.assertRaises(ValueError): eh.pull(folder,'gao',True)
            self.assertFalse(list(Path(d).iterdir()))
    def test_race(self):
        req=request(project('bob/other','lb'))
        req['preferred']=247
        def advance(parent,files,msg):
            if parent=='first': raise gh.Race()
            self.stored=files
            return 'third'
        with patch.object(gh,'advance',advance), patch.object(gh,'snapshot',return_value=('second',self.r)), \
             patch.object(gh,'getfile',side_effect=lambda rev,path:self.stored[path]),\
             patch.object(gh.time,'time',return_value=2),redirect_stderr(io.StringIO()):
            rev,e,status=gh.transact(req,'bob',True,True,('first',c.empty()))
        self.assertEqual((rev,e['slot'],status),('third',248,'confirmed'))
    def test_pr_head(self):
        head='a'*40
        fork={'owner':{'login':'Alice','id':2},'full_name':'Alice/hota-hero-specialty-patch','fork':True}
        pr={'state':'open','draft':False,'user':{'login':'alice','id':2},'head':{'repo':fork,'sha':head},
            'base':{'ref':gh.BRANCH},'changed_files':1}
        files=[{'status':'added','filename':'DeveloperKit/sandbox/inbox/alice/my-unit.json'}]
        def api(endpoint):return files if endpoint.endswith('/files') else pr
        with patch.object(gh,'api',side_effect=api),patch.object(gh,'getfile',return_value=c.encode(request(self.p))) as read:
            self.assertEqual(gh.review(7,True,head)[1:],('alice',head))
            read.assert_called_with(head,files[0]['filename'],fork['full_name'].lower())
            with self.assertRaises(ValueError): gh.review(7,True,'b'*40)
            pr['changed_files']=2
            with self.assertRaises(ValueError): gh.review(7,True,head)
    def test_fork_request(self):
        info={'fork':True,'parent':{'full_name':gh.REPO}}
        api_results=[info,{},dict(html_url='pending')]
        with patch.object(gh,'api',side_effect=api_results) as api,patch.object(gh,'snapshot',return_value=('a'*40,c.empty())),\
             patch.object(gh,'parented',return_value='b'*40) as make:
            result=gh.propose(request(self.p),'alice',True)
            self.assertFalse(result['slot_confirmed'])
            self.assertEqual(list(make.call_args.args[2]),['DeveloperKit/sandbox/inbox/alice/my-unit.json'])
            self.assertEqual(api.call_args.args[2]['base'],'devkit-104')
if __name__=='__main__':
    unittest.main()
