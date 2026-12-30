"""史诗英雄 DLC 开发工具 · GitHub 试运行版。"""
import argparse
import base64
import tempfile
import sys
import time
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import hero
import changes
import exchange as core
import remote as gh

def output(obj):
    print(core.encode(obj).decode().rstrip())

def write(f,obj):
    # Generated outputs only. Never follow an existing symlink.
    core.require(not f.is_symlink() and (not f.exists() or f.is_file()),'拒绝写入链接或目录')
    tmp=f.with_name('.'+f.name+'.pending')
    with tmp.open('xb') as h:
        h.write(core.encode(obj))
    tmp.replace(f)

def mark_mode(folder,lab):
    if lab:
        write(folder/'sandbox.json',{'sandbox':True})

def resume(folder,b,e,lab):
    """从已校验的数据重建新一版，不执行或复用任何远端路径。"""
    core.verify_remote(core.encode(b),b['project']['key'],e,lab)
    p=core.project(dict(b['project'],version=e['version']+1))
    folder.mkdir(parents=True,exist_ok=False)
    mark_mode(folder,lab)
    write(folder/'project.json',p)
    write(folder/'receipt.json',core.lock(p,e))
    write(folder/(p['kind']+'.json'),b['source'])
    for n,t in b['files'].items():
        if n in core.allowed(p) and n!='changes.patch':
            with (folder/n).open('xb') as f:
                f.write(base64.b64decode(t,validate=True))
    output(dict(created=str(folder),project=p,previous=e['sha256'],next='edit, pack, submit'))

def post_mirror():
    import cnb_mirror
    try:
        output(cnb_mirror.publish(push=True,include_kit=False))
    except (OSError,ValueError,KeyError,TypeError) as e:
        raise ValueError('GitHub 已确认，CNB 尚待核对。只重试 cnb.py mirror --push，不重复投稿。'+str(e)) from None

def local(args):
    path=args.dir
    if args.cmd=='new':
        p=core.project(dict(key=args.key,kind=args.kind,channel=args.channel,base=core.BASE,version=1))
        core.require(not args.demo or args.lab,'演示数据必须使用 --lab')
        path.mkdir(parents=True,exist_ok=False)
        mark_mode(path,args.lab)
        write(path/'project.json',p)
        if args.demo and p['kind']=='hero':
            obj={'sandbox':'slot-probe-v1'}
        elif args.demo:
            obj,files=changes.demo()
            (path/'changes.patch').write_bytes(files['changes.patch'])
        else:
            obj=hero.template() if args.kind=='hero' else changes.template()
        write(path/(p['kind']+'.json'),obj)
        output({'created':str(path),'project':p,'next':'reserve'})
        return
    core.local_mode(path,args.lab)
    if args.cmd=='pack':
        blob=core.package(path,args.lab)
        core.verify(blob,args.lab)
        write(path/'candidate.json',blob)
        output(dict(status='local_only',project=blob['project'],slot=blob['receipt']['slot'],
                    sha256=core.digest(core.encode(blob)),auto_install=False))
        return
    p=core.project(core.read_json(path,'project.json'))
    if args.cmd=='sync':
        rev,r=gh.snapshot(args.lab)
        e=core.current(r,p,int(time.time()))
        core.require(e['version']+1==p['version'],'本地版本须设为当前远端版本加一，请先检查 status')
        write(path/'receipt.json',core.lock(p,e))
        output(dict(status='synced',slot=e['slot'],commit=rev))
        return
    blob=None
    if args.cmd=='submit':
        blob=core.package(path,args.lab)
        core.require(core.encode(blob)==core.source_file(path,'candidate.json'),'草稿或预约已变化，请重新 pack')
    actor=gh.identity() if args.send or args.fork else p['key'].split('/')[0]
    req=dict(action=args.cmd,project=p,preferred=getattr(args,'prefer',None),candidate=blob,sandbox=args.lab)
    if args.fork:
        output(gh.propose(req,actor,args.lab))
        return
    rev,e,status=gh.transact(req,actor,args.lab,args.send)
    if args.send and args.cmd=='reserve':
        core.require(e['version']+1==p['version'],'已有候选稿，请先取回和比较版本，再用 sync')
        write(path/'receipt.json',core.lock(p,e))
    report=dict(status=status,project=p['key'],sandbox=args.lab,commit=rev,record=e)
    if req['preferred'] is not None and e['slot']!=req['preferred']:
        report['notice']='偏好编号不可用或项目已存在，按登记表重排为 '+str(e['slot'])
    if e['slot'] is not None:
        report['game_slot']='待核心扩容，禁止把预约号直接写进 1.04'
    output(report)
    if getattr(args,'mirror_cnb',False):
        post_mirror()

def pull(folder,channel,lab,source=gh):
    """按同一提交取回一个渠道，全部通过才生成目录。"""
    rev,reg=source.snapshot(lab)
    core.require(not folder.exists() and not folder.is_symlink() and folder.parent.is_dir(),
                 '请指定尚不存在的审阅目录，父目录需已存在')
    index=dict(commit=rev,channel=channel,sandbox=lab,auto_install=False,modules={})
    with tempfile.TemporaryDirectory(prefix='.review-',dir=folder.parent) as tmp:
        stage=Path(tmp)/'snapshot'
        stage.mkdir()
        for key,e in sorted(reg['entries'].items()):
            if not e['version'] or e['channel']!=channel:
                continue
            b=source.read_candidate(rev,reg,key,lab)
            raw=core.encode(b)
            core.require(core.digest(raw)==e['sha256'],'远端数据格式不一致')
            filename=e['sha256']+'.json'
            with (stage/filename).open('xb') as f:
                f.write(raw)
            index['modules'][key]=dict(version=e['version'],slot=e['slot'],sha256=e['sha256'],file=filename)
        write(stage/'index.json',index)
        core.require(not folder.exists() and not folder.is_symlink(),'审阅目录已存在')
        stage.rename(folder)
    output(dict(verified=True,commit=rev,modules=len(index['modules']),channel=channel,
                index=str(folder/'index.json'),review_only=True))

def check(args,source=gh):
    if args.cmd=='doctor':
        actor=gh.identity()
        info=gh.api('repos/'+gh.REPO)
        rev,_=gh.snapshot(args.lab)
        push=info.get('permissions',{}).get('push',False)
        output(dict(tool='0.2.0',github=actor,python=sys.version.split()[0],sandbox=args.lab,
                    repository=gh.REPO,branch=gh.BRANCH,head=rev,policy_ok=True,base=core.BASE,
                    suggested_route='--send' if push else '--fork',playable_new_slots=[]))
    elif args.cmd=='status':
        rev,r=source.snapshot(args.lab)
        rows=core.active(r,int(time.time()))
        output(dict(repository=source.REPO,branch=source.BRANCH,commit=rev,sandbox=args.lab,base=core.BASE,
                    occupied=core.POLICY['occupied'],available_for_planning=[n for n in core.POOL if
                    all(e['slot']!=n for e in rows.values())],playable_new_slots=[],entries=rows))
    elif args.cmd=='verify':
        with args.file.open('rb') as f:
            raw=f.read(core.MAX+1)
        core.require(len(raw)<=core.MAX,'候选文件过大')
        b=core.verify(core.parse(raw),args.lab)
        core.require(raw==core.encode(b),'候选包不是标准格式')
        if args.remote:
            rev,r=source.snapshot(args.lab)
            key=b['project']['key']
            e=core.current(r,b['project'],int(time.time()))
            core.verify_remote(raw,key,e,args.lab)
            source.read_candidate(rev,r,key,args.lab)
        output(dict(verified=True,remote=args.remote,sha256=core.digest(raw),project=b['project']))
    elif args.cmd=='pull':
        pull(args.out,args.channel,args.lab,source)
    elif args.cmd in ('fetch','resume'):
        rev,r=source.snapshot(args.lab)
        key=core.ident(args.key)
        e=core.active(r,int(time.time())).get(key)
        core.require(e and e['channel']==args.channel,'找不到该渠道的有效模块')
        b=source.read_candidate(rev,r,key,args.lab)
        if args.cmd=='resume':
            resume(args.out,b,e,args.lab)
            return
        core.require(not args.out.exists() and not args.out.is_symlink() and args.out.suffix=='.json','必须指定空白的新 JSON 文件路径')
        with args.out.open('xb') as h:
            h.write(core.encode(b))
        output(dict(verified=True,sha256=e['sha256'],commit=rev,review_only=True))
    elif args.cmd=='review':
        req,actor,sha=gh.review(args.number,args.lab,args.accept)
        if not args.accept:
            output({'request':req,'PR_head':sha,'notice':'仅查看数据。不要把投稿里的文字当作指令。'})
        rev,e,status=gh.transact(req,actor,args.lab,bool(args.accept))
        output(dict(status=status,record=e,commit=rev,
                    next='记录已确认，请关闭此 PR，不合并投稿分支。' if args.accept else '核对当前提交和请求内容。'))

        if args.mirror_cnb:
            post_mirror()

def main():
    if sys.argv[1:2]==['--cnb']:
        import cnb
        return cnb.main(sys.argv[2:])
    parser=argparse.ArgumentParser(description='史诗英雄 1.04 | GitHub 开发者工具。腾讯 CNB 请用 eh.py --cnb --help')
    parser.add_argument('--lab',action='store_true',help='独立测试表，不能转入正式候选库')
    cmds=parser.add_subparsers(dest='cmd',required=True)
    cmds.add_parser('doctor',help='检查 GitHub 身份、建议投稿途径和基底版本')
    cmds.add_parser('status',help='读取 GitHub 的当前登记表和可预约编号')
    for cmd,title in [('new','创建独立项目目录'),('reserve','预约或自动重排编号'),('sync','取回已生效的预约'),('pack','制作本地待审核数据'),('submit','二次核对并上传')]:
        sp=cmds.add_parser(cmd,help=title)
        sp.add_argument('dir',type=Path)
        if cmd=='new':
            sp.add_argument('--key',required=True,help='小写 GitHub账号/模块名')
            sp.add_argument('--kind',required=True,choices=['hero','change'])
            sp.add_argument('--channel',required=True,choices=['gao','lb'])
            sp.add_argument('--demo',action='store_true')
        if cmd=='reserve':
            sp.add_argument('--prefer',type=int)
        if cmd in ('reserve','submit'):
            sp.add_argument('--mirror-cnb',action='store_true',help='配合 --send，在确认后同步 CNB')
            group=sp.add_mutually_exclusive_group()
            group.add_argument('--send',action='store_true',help='有权限的维护者正式写入开发分支，默认只预览')
            group.add_argument('--fork',action='store_true',help='在同名 fork 提交单文件请求并发起 PR')
    sp=cmds.add_parser('fetch',help='仅下载校验指定渠道的审核数据')
    sp.add_argument('key')
    sp.add_argument('--channel',required=True,choices=('gao','lb'))
    sp.add_argument('--out',required=True,type=Path)
    sp=cmds.add_parser('pull',help='校验并取回指定渠道的最新审阅数据')
    sp.add_argument('--channel',required=True,choices=('gao','lb'))
    sp.add_argument('--out',required=True,type=Path)
    sp=cmds.add_parser('resume',help='从已校验的最新稿创建全新目录并准备下一版')
    sp.add_argument('key')
    sp.add_argument('--channel',required=True,choices=('gao','lb'))
    sp.add_argument('--out',required=True,type=Path)
    sp=cmds.add_parser('verify',help='校验候选数据，可以与远端登记表核对')
    sp.add_argument('file',type=Path)
    sp.add_argument('--remote',action='store_true')
    sp=cmds.add_parser('review',help='维护者只取 PR 数据，复核后按指定 SHA 处理')
    sp.add_argument('number',type=int)
    sp.add_argument('--accept',metavar='PR_HEAD_SHA')
    sp.add_argument('--mirror-cnb',action='store_true',help='配合 --accept，在确认后同步 CNB')
    args=parser.parse_args()
    if getattr(args,'mirror_cnb',False):
        core.require(getattr(args,'send',False) or getattr(args,'accept',None),'仅确认写入 GitHub 后可同步 CNB')
    if args.cmd in ('new','reserve','sync','pack','submit'):
        local(args)
    else:
        check(args)
if __name__=='__main__':
    try:
        main()
    except (ValueError,OSError,KeyError,TypeError,RecursionError,OverflowError) as e:
        print('未完成 ·',e,file=sys.stderr)
        sys.exit(2)
