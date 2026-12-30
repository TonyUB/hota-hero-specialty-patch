"""GitHub transport. One parent, atomic registry + package, no force pushes."""
import base64
import json
import os
import re
import subprocess
import time
import sys
from exchange import (require, encode, parse, POLICY, validreg, verify, verify_remote,
                      active, current, allocate, candidate, location, digest, project, ident, schema)

REPO='TonyUB/hota-hero-specialty-patch'
BRANCH='devkit-104'
PREFIX='DeveloperKit/'
MAX_TRIES=5
class Race(ValueError):
    pass

def api(endpoint,method='GET',data=None):
    cmd=['gh','api','--hostname','github.com','--method',method,endpoint]
    if data is not None:
        cmd+=['--input','-']
    env=os.environ.copy()
    env.update(GH_PROMPT_DISABLED='1',GH_NO_UPDATE_NOTIFIER='1',GH_PAGER='cat')
    try:
        r=subprocess.run(cmd,input=encode(data) if data is not None else b'',capture_output=True,env=env,timeout=50)
    except FileNotFoundError:
        raise ValueError('找不到 GitHub CLI，需安装 gh。') from None
    except subprocess.TimeoutExpired:
        raise ValueError('GitHub 超时。结果尚未确定，请检查远端记录后再重试。') from None
    if r.returncode:
        msg=r.stderr.decode('utf8','replace')
        match=re.search(r'HTTP (\d+)',msg)
        code=match.group(1) if match else '网络/身份'
        raise ValueError('GitHub 请求失败 '+code+'。检查 gh auth status、仓库权限与网络。不要在聊天中粘贴令牌。')
    return json.loads(r.stdout)

def object_id(value):
    require(type(value) is str and re.fullmatch('[0-9a-f]{40}',value),'GitHub 对象标识异常')
    return value

def identity():
    name=api('user')['login'].lower()
    ident(name+'/account')
    return name

def head():
    return object_id(api('repos/'+REPO+'/git/ref/heads/'+BRANCH)['object']['sha'])

def getfile(sha,path,repo=REPO):
    data=api('repos/'+repo+'/contents/'+path+'?ref='+object_id(sha))
    require(type(data) is dict and data.get('type')=='file' and data['path']==path and
            data.get('encoding')=='base64' and data['size']<=900000,'仓库文件类型、大小或路径不符')
    b=base64.b64decode(data['content'])
    require(len(b)==data['size'],'仓库文件不完整')
    return b

def parented(repo,sha,files,message):
    # Only caller-selected, validated paths reach this routine.
    root='repos/'+repo+'/git/'
    tree=object_id(api(root+'commits/'+object_id(sha))['tree']['sha'])
    entries=[dict(path=p,mode='100644',type='blob',content=b.decode('utf8')) for p,b in sorted(files.items())]
    tree2=object_id(api(root+'trees','POST',dict(base_tree=tree,tree=entries))['sha'])
    require(tree!=tree2,'该请求已存在，无需重复提交')
    return object_id(api(root+'commits','POST',dict(message=message,tree=tree2,parents=[sha]))['sha'])

def advance(parent,files,message):
    new=parented(REPO,parent,files,message)
    # Even if a second writer lands after this last check, non-fast-forward
    # is rejected by the server. A timeout is never treated as success.
    if head()!=parent:
        raise Race('远端已有更新')
    try:
        saved=api('repos/'+REPO+'/git/refs/heads/'+BRANCH,'PATCH',dict(sha=new,force=False))
        require(saved['object']['sha']==new,'GitHub 未确认新版本')
    except ValueError:
        latest=head()
        if latest==new:
            return new
        if latest!=parent:
            raise Race('远端已前进，重新核对') from None
        raise
    return new

def folder(lab):
    return PREFIX+('sandbox/' if lab else '')

def snapshot(lab):
    sha=head()
    p=parse(getfile(sha,PREFIX+'policy.json'))
    require(encode(p)==encode(POLICY),'GitHub 基线或占位规则已更新。请获取新版工具')
    r=validreg(parse(getfile(sha,folder(lab)+'registry.json')))
    return sha,r

def read_candidate(sha,reg,key,lab):
    e=reg['entries'][ident(key)]
    require(e['version']>0,'该项目只有预约，尚无候选包')
    raw=getfile(sha,folder(lab)+location(key,e))
    return verify_remote(raw,key,e,lab)

def check_request(req,actor,lab):
    schema(req,'action project preferred candidate sandbox')
    require(req['sandbox'] is lab,'请核对沙盒模式')
    p=project(req['project'])
    require(p['key'].split('/')[0]==actor,'命名空间只能使用提交人的 GitHub 登录名')
    if req['action']=='reserve':
        require(req['candidate'] is None,'预约请求不能带包')
    else:
        require(req['action']=='submit' and req['preferred'] is None,'请求类型异常')
        b=verify(req['candidate'],lab)
        require(encode(b['project'])==encode(p),'候选包与项目不一致')
    return p

def published_base():
    rel=api('repos/'+REPO+'/releases/latest')
    require(rel.get('tag_name')=='epic-heroes-v1.04' and
            any(item['name']=='Epic_Heroes_V1.04.zip' and item.get('digest')=='sha256:'+POLICY['published_zip_sha256']
                for item in rel['assets']),'公开版 ZIP 或版本已变，须先更新编号表和基线')
def public_owner(actor,lab):
    require(not actor.startswith('cnb_'),'CNB 项目须经 CNB 合并请求核对作者')
    if lab:
        return None
    published_base()
    info=api('users/'+actor)
    require(info['login'].lower()==actor and type(info['id']) is int and info['id']>0,'请核对 GitHub 账号')
    return info['id']

def check_targets(parent,reg,req,lab,reader=None):
    # 两个 DLC 可以同时开启。同一个逻辑位置只有一个未经验证的提案。
    if req['action']!='submit' or req['project']['kind']!='change':
        return
    def targets(b):
        return {(x['scope'],x['event'],x['parameter']) for x in b['source']['rules']}
    mine=targets(req['candidate'])
    for k,e in reg['entries'].items():
        if k!=req['project']['key'] and e['kind']=='change' and e['version']>0:
            overlap=mine & targets((reader or read_candidate)(parent,reg,k,lab))
            require(not overlap,'规则位置与 '+k+' 冲突，请与维护者协调 '+str(sorted(overlap)[:3]))

def plan(reg,req,actor,lab,now,owner_id=None):
    p=check_request(req,actor,lab)
    cnb=actor.startswith('cnb_')
    if cnb or not lab:
        if cnb:
            require(type(owner_id) is str and re.fullmatch('cnb:[a-f0-9]{64}',owner_id),'须核验 CNB 账号')
        else:
            require(type(owner_id) is int and owner_id>0,'请核验 GitHub 账号')
        previous=active(reg,now).get(p['key'])
        require(not previous or previous.get('owner_id')==owner_id,'项目最初登记的账号编号不同，请联系维护者')
    if req['action']=='reserve':
        new,row=allocate(reg,p,req['preferred'],now)
        if (cnb or not lab) and new!=reg:
            row['owner_id']=owner_id
        return new,row
    new=candidate(reg,req['candidate'],now,lab)
    return new,new['entries'][p['key']]

def transact(req,actor,lab,write=False,first=None,*,cnb_owner=None):
    p=check_request(req,actor,lab)
    key=p['key']
    prefix=folder(lab)
    for attempt in range(MAX_TRIES):
        parent,reg=first if first is not None and attempt==0 else snapshot(lab)
        now=int(time.time())
        if cnb_owner is not None:
            require(actor.startswith('cnb_') and first is None,'跨平台身份不符')
            if not lab:
                published_base()
            owner=cnb_owner
        else:
            owner=public_owner(actor,lab)
        new,e=plan(reg,req,actor,lab,now,owner)
        check_targets(parent,reg,req,lab)
        submit=req['action']=='submit'
        if new==reg or not write:
            if submit and new==reg:
                read_candidate(parent,new,key,lab)
            return parent,e,('unchanged' if new==reg else 'preview')
        require(len(encode(new))<=900000,'登记表超限，请联系维护者扩容')
        files={prefix+'registry.json':encode(new)}
        if submit:
            files[prefix+location(key,e)]=encode(req['candidate'])
        message=('演练' if lab else 'DLC')+' · '+('上传候选稿' if submit else '预约')+' '+key+' / '+p['channel']
        try:
            rev=advance(parent,files,message)
        except Race:
            print('同一分支有并发更新，重新读取身份、编号和版本。',file=sys.stderr)
            continue
        confirmed=validreg(parse(getfile(rev,prefix+'registry.json')))
        require(confirmed==new,'GitHub 回读登记表不一致')
        if submit:
            read_candidate(rev,confirmed,key,lab)
        return rev,e,'confirmed'
    raise Race('并发更新较多，未取得确认。请重新运行。')

def propose(req,actor,lab):
    # A contributor only writes a one-file request to a fresh branch of
    # their existing public fork. This is never merged as executable code.
    p=check_request(req,actor,lab)
    parent,reg=snapshot(lab)
    new,e=plan(reg,req,actor,lab,int(time.time()),public_owner(actor,lab))
    check_targets(parent,reg,req,lab)
    require(new!=reg,'请求已生效，请直接 sync 或查看 status')
    me=actor+'/'+REPO.split('/')[1]
    require(me.lower()!=REPO.lower(),'仓库所有者请使用 --send')
    info=api('repos/'+me)
    require(info.get('fork') and info.get('parent',{}).get('full_name','').lower()==REPO.lower(),
            '需要一个由官方仓库派生且同名的个人 fork')
    action=req['action']
    path=folder(lab)+'inbox/'+p['key']+'.json'
    sha=parented(me,parent,{path:encode(req)},action+' '+p['key'])
    branch='eh-'+action+'-'+sha[:12]
    api('repos/'+me+'/git/refs','POST',{'ref':'refs/heads/'+branch,'sha':sha})
    pr=api('repos/'+REPO+'/pulls','POST',dict(base=BRANCH,head=actor+':'+branch,
        title='[DLC] '+action+' '+p['key'],body='请维护者用开发工具 review 校验数据。不要直接合并该分支。'))
    return {'status':'pending_review','pr':pr['html_url'],'expected':sha,'slot_confirmed':False}

def review(num,lab,expected):
    require(num>0,'PR 编号无效')
    path='repos/'+REPO+'/pulls/'+str(num)
    pr=api(path)
    require(pr['state']=='open' and not pr['draft'] and pr['base']['ref']==BRANCH and pr['changed_files']==1,'PR 必须为开发分支的单文件待审请求')
    actor=pr['user']['login'].lower()
    fork=pr['head'].get('repo')
    ident(actor+'/account')
    expected_repo=actor+'/'+REPO.split('/')[1]
    require(fork and fork.get('fork') and fork['owner']['login'].lower()==actor and
            fork['full_name'].lower()==expected_repo.lower(),'请核对投稿人及同名 fork 的归属')
    require(pr['user']['id']==fork['owner']['id'] and (lab or pr['user']['id']==public_owner(actor,lab)),'投稿账号已发生变化')
    revision=object_id(pr['head']['sha'])
    files=api(path+'/files')
    require(len(files)==1 and files[0]['status']=='added','只能提交新增的请求文件')
    name=files[0]['filename']
    prefix=folder(lab)+'inbox/'
    require(name.startswith(prefix) and name.endswith('.json'),'PR 目录不符')
    key=ident(name[len(prefix):-5])
    req=parse(getfile(revision,name,expected_repo))
    require(check_request(req,actor,lab)['key']==key,'路径与项目名不一致')
    if expected:
        require(object_id(expected)==revision,'PR 已变动，请重新审核')
        again=api(path)
        require(again['state']=='open' and not again['draft'] and again['head']['sha']==revision and
                again['base']['ref']==BRANCH and again['changed_files']==1,'PR 已变动，请重新审核')
    return req,actor,revision
