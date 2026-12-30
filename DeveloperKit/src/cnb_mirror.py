"""固定 GitHub 提交生成双渠道快照；CNB 读者无需 GitHub 登录。"""
import time,io,zipfile
from pathlib import Path
import exchange as c, remote as gh, cnb_git as git
from cnb_pr import CNB,BRANCH

LIMIT=16*1024*1024
REPO=CNB
def mode(lab):
    return 'sandbox' if lab else 'registry'

def pack():
    sha=gh.head()
    p=c.parse(gh.getfile(sha,'DeveloperKit/policy.json'))
    c.require(c.encode(p)==c.encode(c.POLICY),'请先更新工具的开发基底')
    snap=dict(schema=1,github=gh.REPO,branch=BRANCH,source_commit=sha,policy=p)
    for lab in (False,True):
        r=c.validreg(c.parse(gh.getfile(sha,gh.folder(lab)+'registry.json')))
        bodies={k:gh.read_candidate(sha,r,k,lab) for k,e in r['entries'].items() if e['version']}
        snap[mode(lab)]={'table':r,'candidates':bodies}
    raw=c.encode(snap)
    validate(raw)
    return sha,raw

def validate(raw):
    snap=c.parse(raw,limit=LIMIT)
    c.schema(snap,'schema github branch source_commit policy registry sandbox')
    c.require(type(snap['schema']) is int and snap['schema']==1 and snap['github']==gh.REPO and snap['branch']==BRANCH
              and c.encode(snap['policy'])==c.encode(c.POLICY),'快照来源、版本或策略不符')
    gh.object_id(snap['source_commit'])
    for lab in (False,True):
        block=snap[mode(lab)]
        c.schema(block,'table candidates')
        r=c.validreg(block['table'])
        bodies=block['candidates']
        c.require(type(bodies) is dict and set(bodies)=={k for k,e in r['entries'].items() if e['version']},
                  '候选包与快照目录不匹配')
        for k,e in r['entries'].items():
            if not lab or k.startswith('cnb_'):
                c.require('owner_id' in e,'缺少项目所有人')
            if e['version']:
                c.verify_remote(c.encode(bodies[k]),k,e,lab)
    return snap

class Source:
    REPO=CNB
    BRANCH=BRANCH
    def __init__(self,local=None):
        self.local=local
        self.data=None
        self.state=None
    def snapshot(self,lab):
        if self.data is None:
            if self.local is not None:
                with self.local.open('rb') as f:
                    raw=f.read(LIMIT+1)
            else:
                self.state=git.state()
                c.require(self.state['dev'],'CNB 尚未建立开发分支。请维护者运行 mirror，或使用 --snapshot 仅离线核查。')
                raw=git.raw(self.state['dev'],git.SNAP)
            self.data=validate(raw)
        return self.data['source_commit'], self.data[mode(lab)]['table']
    def read_candidate(self,rev,r,key,lab):
        actual,table=self.snapshot(lab)
        c.require(rev==actual and r==table,'快照混用')
        e=r['entries'][c.ident(key)]
        c.require(e['version']>0,'尚未提交候选稿')
        b=self.data[mode(lab)]['candidates'][key]
        return c.verify_remote(c.encode(b),key,e,lab)

def bundle(include_kit):
    rev,raw=pack()
    files={git.SNAP:raw}
    if include_kit:
        prefix='DeveloperKit/'
        package=gh.getfile(rev,prefix+git.ZIP)
        checksum=gh.getfile(rev,prefix+git.ZIP+'.sha256')
        c.require(checksum==(c.digest(package)+'  '+git.ZIP+'\n').encode('ascii'),'GitHub 工具包校验值不同')
        with zipfile.ZipFile(io.BytesIO(package)) as z:
            entries=z.infolist()
            c.require(len(entries)<=32 and len(set(z.namelist()))==len(entries) and
                      sum(x.file_size for x in entries)<=2_000_000 and z.testzip() is None,'GitHub 工具包损坏')
            c.require(all(x in z.namelist() for x in ('cnb.py','eh.py','CNB.md','policy.json')) and
                      c.encode(c.parse(z.read('policy.json')))==c.encode(c.POLICY),'请先在 GitHub 发布兼容的双平台工具')
            files['CNB.md']=z.read('CNB.md')
        files.update({git.ZIP:package,git.ZIP+'.sha256':checksum})
    return rev,files

def publish(out=None,push=False,dry=False,include_kit=True):
    state=git.state()
    gh.published_base()
    c.require(state['tag'],'未找到 CNB 正式版标签，请维护者核查')
    rev,files=bundle(include_kit)
    def guard():
        c.require(gh.head()==rev,'GitHub 分支已更新，请重新生成快照')
    guard()
    info={'source_commit':rev,'branch':BRANCH,'cnb_head':state['dev'],
          'files':{n:c.digest(b) for n,b in files.items()},'status':'preview'}
    if out:
        out.mkdir(exist_ok=False)
        for n,b in files.items():
            with (out/n).open('xb') as f:
                f.write(b)
        info['out']=str(out)
    if push or dry:
        info.update(git.publish(files,state,guard=guard,dry=dry))
        if not dry:
            for name,data in files.items():
                for attempt in range(3):
                    try:
                        c.require(git.raw(info['commit'],name)==data,'CNB 回读与源文件不一致')
                        break
                    except (OSError,ValueError):
                        if attempt==2:
                            raise ValueError('远端已存在提交 '+info['commit']+'，公开文件回读未通过。请先核查，切勿重复占号。') from None
                        time.sleep(1+attempt)
            current=git.state()
            c.require(current['main']==state['main'] and current['tag']==state['tag'] and current['dev']==info['commit'],
                      '回读后分支或标签已有变化，请检查')
            info['verified']=True
            info['still_current']=gh.head()==rev
    return info
