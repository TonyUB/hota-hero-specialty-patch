"""本地 Git 实测与跨库一致性测试，不访问外网。"""
import sys,tempfile,unittest,io,shutil
from pathlib import Path
from copy import deepcopy
from contextlib import redirect_stdout
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import exchange as c, cnb_mirror as m, cnb_git as g, cnb_pr as pr, remote as gh, cnb

def p(key,channel='gao'):
    return dict(key=key,channel=channel,kind='hero',version=1,base=c.BASE)
def req(project,body=None,lab=True):
    return dict(action='reserve' if body is None else 'submit',preferred=247 if body is None else None,
                project=project,candidate=body,sandbox=lab)
def snap():
    d=dict(schema=1,github=gh.REPO,branch=gh.BRANCH,source_commit='a'*40,policy=deepcopy(c.POLICY))
    d['registry']=dict(table=c.empty(),candidates={})
    r=c.empty()
    bodies={}
    for item in [p('bob/lab'),p('alice/lab','lb')]:
        r,e=c.allocate(r,item,247,1)
        b=c.build(item,c.lock(item,e),{'sandbox':'slot-probe-v1'},{},True)
        r=c.candidate(r,b,2,True)
        bodies[item['key']]=b
    d['sandbox']=dict(table=r,candidates=bodies)
    return d

class Cross(unittest.TestCase):
    def setUp(self):
        self.d=snap()
        self.a=pr.namespace('cnb.Probe')
        self.uid='cnb:'+'2'*64
        self.p=p(self.a+'/test')
    def test_preview(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'snap'
            f.write_bytes(c.encode(self.d))
            src=m.Source(f)
            self.assertEqual(cnb.preview(req(self.p),src)['proposed_slot'],249)
            self.assertEqual(cnb.preview(req(self.p,lab=False),src)['proposed_slot'],247)
            self.assertFalse(src.snapshot(False)[1]['entries'])
    def test_mix(self):
        for mod in ('policy','source','lab','file','extra','owner'):
            b=deepcopy(self.d)
            if mod=='policy': b['policy']['occupied']=[]
            if mod=='source': b['source_commit']='devkit-104'
            if mod=='lab': b['registry']=b['sandbox']
            if mod=='file': b['sandbox']['candidates']['alice/lab']['auto_install']=True
            if mod=='extra': b['sandbox']['candidates'].pop('alice/lab')
            if mod=='owner': b['sandbox']['table']['entries']['bob/lab']['owner_id']=self.uid
            with self.assertRaises(ValueError): m.validate(c.encode(b))
    def test_owner(self):
        reg,e=gh.plan(c.empty(),req(self.p,lab=False),self.a,False,1,self.uid)
        self.assertEqual(c.validreg(reg)['entries'][self.p['key']]['owner_id'],self.uid)
        with self.assertRaises(ValueError):
            gh.plan(reg,req(self.p,lab=False),self.a,False,2,'cnb:'+'d'*64)
        with self.assertRaises(ValueError): gh.public_owner(self.a,True)
        with self.assertRaises(ValueError): gh.plan(reg,req(self.p,lab=False),self.a,False,2,5432)
        with self.assertRaises(ValueError): gh.plan(reg,req(self.p,lab=False),'alice',False,2,5432)
    def test_race(self):
        stale=self.d['sandbox']['table']
        new,_=c.allocate(stale,p('carol/third'),249,25)
        def send(parent,files,msg):
            if parent=='old': raise gh.Race()
            self.files=files
            return 'newer'
        with patch.object(gh,'snapshot',side_effect=[('old',stale),('new',new)]),\
             patch.object(gh,'advance',send),patch.object(gh.time,'time',return_value=26),\
             patch.object(gh,'getfile',side_effect=lambda rev,path:self.files[path]),\
             patch.object(gh.sys,'stderr',io.StringIO()):
            _,e,status=gh.transact(req(self.p),self.a,True,True,cnb_owner=self.uid)
        self.assertEqual((status,e['slot']),('confirmed',250))
    def test_approve_and_submit(self):
        reg,e=gh.plan(c.empty(),req(self.p),self.a,True,1,self.uid)
        b=c.build(self.p,c.lock(self.p,e),{'sandbox':'slot-probe-v1'},{},True)
        r,e=gh.plan(reg,req(self.p,b),self.a,True,2,self.uid)
        self.assertEqual(c.verify_remote(c.encode(b),self.p['key'],e,True),b)
        self.assertEqual(gh.plan(r,req(self.p,b),self.a,True,3,self.uid)[0],r)
        with self.assertRaises(ValueError):
            gh.plan(r,req(self.p,b),self.a,True,3,'cnb:'+'4'*64)
    def test_late_edit(self):
        with patch.object(gh,'published_base'),patch.object(m,'bundle',return_value=('x',{g.SNAP:b'x'})),patch.object(g,'state',return_value={'tag':'t','dev':None}),\
             patch.object(gh,'head',return_value='y'),patch.object(g,'publish') as mock:
            with self.assertRaises(ValueError):m.publish(push=True)
            mock.assert_not_called()
    def test_no_transfer(self):
        for name in ['https://cnb.cool/x/y','root/../main','abc?token=x','foo/.git/xx','repo\\abc','foo/bar.git']:
            with self.assertRaises(ValueError):g.url(name)
        for dest in ['main','tags/main','refs/heads/main','--help']:
            with self.assertRaises(ValueError):g.publish({g.SNAP:b''},{},branch=dest)
        with self.assertRaises(ValueError):g.publish({'.cnb.yml':b'bad',g.SNAP:b''},{})
    def test_offline_no_send(self):
        with tempfile.TemporaryDirectory() as tmp,redirect_stdout(io.StringIO()):
            f=Path(tmp)/'snap'
            f.write_bytes(c.encode(self.d))
            folder=str(Path(tmp)/'project')
            cnb.main(['--lab','new',folder,'--account','cnb.Probe','--module','test','--channel','gao','--kind','hero','--demo'])
            with self.assertRaises(ValueError):cnb.main(['--snapshot',str(f),'--lab','reserve',folder,'--fork','foo/bar'])
            with self.assertRaises(ValueError):cnb.main(['--snapshot',str(f),'--lab','sync',folder])
            with patch.object(g,'state',return_value={'dev':'b'*40}),patch.object(g,'raw',return_value=f.read_bytes()):
                cnb.main(['--lab','reserve',folder,'--export',tmp])
                self.assertEqual(len(list(Path(tmp).glob('eh-*.json'))),1)
    @unittest.skipUnless(shutil.which('git'),'requires git')
    def test_git_bare(self):
        with tempfile.TemporaryDirectory() as tmp:
            def run(*a,data=b''):
                return g.git(*a,folder=tmp,data=data).decode().strip()
            run('init','--bare','--object-format=sha1','-q')
            blob=run('hash-object','-w','--stdin',data=b'base')
            tree=run('mktree',data=f'100644 blob {blob}\tREADME.md\n'.encode())
            h=run('commit-tree',tree,'-m','base')
            run('update-ref','refs/heads/main',h)
            run('update-ref','refs/tags/'+g.TAG,h)
            with patch.object(g,'url',return_value=Path(tmp).as_uri()):
                original=g.state()
                files={g.SNAP:c.encode(self.d)}
                self.assertEqual(g.publish(files,original,dry=True)['status'],'dry_run')
                self.assertEqual(g.state(),original)
                rev=g.publish(files,original)['commit']
                self.assertEqual(g.state(),{**original,'dev':rev})
                self.assertEqual(c.parse(g.git('show',rev+':'+g.SNAP,folder=tmp)),self.d)
                self.assertEqual(g.publish(files,g.state())['status'],'unchanged')
                with self.assertRaises(ValueError):g.publish(files,original)
                self.d['source_commit']='c'*40
                second=g.publish({g.SNAP:c.encode(self.d)},g.state())['commit']
                self.assertEqual(run('rev-parse',second+'^'),rev)
                self.assertEqual(run('rev-parse','refs/heads/main'),h)
                data=req(self.p)
                branch='eh-'+c.digest(c.encode(data))[:24]
                r=g.publish({pr.filename(data):c.encode(data)},g.state(),'demo/fork',branch)
                self.assertEqual(run('rev-parse',branch+'^'),second)
                self.assertEqual(g.state()['dev'],second)
if __name__=='__main__':unittest.main()
