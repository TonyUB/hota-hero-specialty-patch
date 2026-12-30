"""CNB Git 传输。公开读取，写入仅交给本机 Git 的凭据管理器。"""
import os, re, subprocess, tempfile, urllib.request
from pathlib import Path
from cnb_pr import CNB, BRANCH
from exchange import require
from remote import object_id

SNAP='EH104.snapshot.json'
ZIP='DeveloperKit104.zip'
MIRROR={SNAP,ZIP,ZIP+'.sha256','CNB.md'}
TAG='epic-heroes-v1.04'

def url(repo):
    require(type(repo) is str and re.fullmatch(r'[A-Za-z0-9_-][A-Za-z0-9_.-]*(?:/[A-Za-z0-9_-][A-Za-z0-9_.-]*)+',repo)
            and len(repo)<=240 and not repo.lower().endswith('.git'),'仅接受 CNB 组织路径/项目名')
    return 'https://cnb.cool/'+repo+'.git'

def git(*args,folder=None,data=None,write=False):
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(
        ('GIT_', 'GCM_', 'GH_TOKEN', 'GITHUB_TOKEN','CNB_TOKEN','CNB_API_TOKEN','SSH_ASKPASS'))}
    env.update(GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='never',
               GIT_AUTHOR_NAME='EpicHeroes DevKit',GIT_AUTHOR_EMAIL='devkit@users.noreply.invalid',
               GIT_COMMITTER_NAME='EpicHeroes DevKit',GIT_COMMITTER_EMAIL='devkit@users.noreply.invalid')
    flags=['-c','credential.interactive=false','-c','credential.useHttpPath=true',
           '-c','credential.username=cnb','-c','http.followRedirects=false',
           '-c','push.followTags=false','-c','core.autocrlf=false']
    if not write:
        flags+=['-c','credential.helper=']
    try:
        result=subprocess.run(['git',*flags,*args],cwd=folder,env=env,input=data or b'',
                              capture_output=True,timeout=100)
    except (OSError,subprocess.TimeoutExpired):
        raise ValueError('Git 不可用或超时，请核对网络与分支后再重试') from None
    if result.returncode!=0:
        if write:
            raise ValueError('Git 未确认推送，请核对远端分支、网络和此仓库的 Git 授权。禁止强推。')
        raise ValueError('Git 读取或本地构建失败，请检查仓库、分支和网络')
    return result.stdout

def refs(repo=CNB):
    text=git('ls-remote',url(repo),'refs/heads/main','refs/heads/'+BRANCH,'refs/tags/'+TAG)
    rows=dict()
    for line in text.decode('ascii').splitlines():
        sha,name=line.split('\t')
        rows[name]=object_id(sha)
    return rows

def state():
    r=refs()
    return {'main':r['refs/heads/main'],'tag':r.get('refs/tags/'+TAG),'dev':r.get('refs/heads/'+BRANCH)}

def raw(revision,name,limit=16777216):
    require(name in MIRROR|{'README.md'},'文件不在镜像清单中')
    path='https://cnb.cool/'+CNB+'/-/git/raw/'+object_id(revision)+'/'+name
    req=urllib.request.Request(path,headers={'User-Agent':'EpicHeroes-DevKit/0.2'})
    with urllib.request.urlopen(req,timeout=35) as f:
        require(f.status==200,'CNB 下载失败')
        buf=f.read(limit+1)
    require(len(buf)<=limit,'CNB 文件超过本工具上限')
    return buf

def publish(files,base,target=CNB,branch=BRANCH,guard=None,dry=False):
    """使用全新临时裸库和指定文件生成单父提交。远端变化时由 Git 拒绝并发覆盖。"""
    official=target.lower()==CNB.lower()
    require(type(files) is dict and files and all(type(v) is bytes for v in files.values()),'文件无效')
    if official:
        require(target==CNB and branch==BRANCH and set(files)<=MIRROR and SNAP in files,'拒绝写入非开发分支或未知文件')
    else:
        require(re.fullmatch(r'eh-[0-9a-f]{24}',branch) and len(files)==1 and
                re.fullmatch(r'eh-[0-9a-f]{64}\.json',next(iter(files))),'稿件和投稿分支名不合法')
    dest=url(target)
    original=base.get('dev')
    parent=object_id(original or base['main'])
    require(official or original,'请等待维护者建立 CNB 开发分支')
    src=BRANCH if original else 'main'
    with tempfile.TemporaryDirectory(prefix='epic-cnb-') as tmp:
        def run(*a,**kw):
            return git(*a,folder=tmp,**kw)
        def sha(*a,**kw):
            return object_id(run(*a,**kw).decode('ascii').strip())
        run('init','--bare','-q','--object-format=sha1')
        run('fetch','--no-tags','-q',url(CNB),'refs/heads/'+src)
        require(sha('rev-parse','FETCH_HEAD')==parent,'CNB 已变化，请重新获取')
        paths=run('ls-tree','-r','--name-only','-z',parent).split(b'\0')
        require(all(p in (b'',b'README.md') or p.decode('ascii') in MIRROR for p in paths),
                '开发分支含预期外文件，请人工核查再发布')
        run('read-tree',parent)
        for name,b in sorted(files.items()):
            blob=sha('hash-object','-w','--stdin',data=b)
            run('update-index','--add','--cacheinfo','100644,'+blob+','+name)
        tree=sha('write-tree')
        if tree==sha('rev-parse',parent+'^{tree}'):
            return {'status':'unchanged','commit':parent}
        message='EpicHeroes developer snapshot' if official else 'EpicHeroes DLC request'
        new=sha('commit-tree',tree,'-p',parent,'-m',message)
        if guard:
            guard()
        require(state()==base,'CNB 已变化，请重读后再提交')
        options=['--dry-run'] if dry else []
        run('push','--porcelain',*options,dest,new+':refs/heads/'+branch,write=True)
        if not dry:
            observed=git('ls-remote',dest,'refs/heads/'+branch).decode().split()
            require(observed and observed[0]==new,'推送后未核对到同一提交，先检查远端')
        return {'status':'dry_run' if dry else 'pushed','commit':new,'branch':branch}
