"""史诗英雄 1.04 的 CNB 开发入口。无 --fork/--accept/--push 时不写远端。"""
import sys, argparse, time, zipfile
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import exchange as c
import eh, remote as gh, cnb_pr as pr, cnb_git as git, cnb_mirror as mirror

def preview(req,src):
    lab=req['sandbox']
    actor=req['project']['key'].split('/')[0]
    c.require(actor.startswith('cnb_'),'GitHub 项目请用 eh.py 原入口')
    p=gh.check_request(req,actor,lab)
    rev,r=src.snapshot(lab)
    now=int(time.time())
    if req['action']=='reserve':
        new,e=c.allocate(r,p,req['preferred'],now)
    else:
        new=c.candidate(r,req['candidate'],now,lab)
        gh.check_targets(rev,r,req,lab,src.read_candidate)
        e=new['entries'][p['key']]
    return dict(status='preview' if new!=r else 'unchanged',source_commit=rev,
                cnb_commit=src.state['dev'] if src.state else None,project=p,
                proposed_slot=e['slot'],confirmed_by_preview=False,filename=pr.filename(req),
                notice='最终编号以维护者复核 GitHub 登记表后返回的回执为准。')

def developer(args,source):
    if args.cmd=='new':
        args.key=pr.namespace(args.account)+'/'+args.module
        eh.local(args)
        return
    c.local_mode(args.dir,args.lab)
    p=c.project(c.read_json(args.dir,'project.json'))
    c.require(p['key'].startswith('cnb_'),'该项目不属于 CNB，请使用 eh.py')
    if args.cmd=='pack':
        eh.local(args)
        return
    if args.cmd=='sync':
        c.require(source.local is None,'离线快照不能确认预约，请在线 sync')
        rev,r=source.snapshot(args.lab)
        row=c.current(r,p,int(time.time()))
        c.require(row['version']+1==p['version'],'本地版本与远端不匹配，先使用 resume 取回最新稿')
        eh.write(args.dir/'receipt.json',c.lock(p,row))
        eh.output(dict(status='synced',source_commit=rev,cnb_commit=source.state['dev'],
                       slot=row['slot'],playable=False))
        return
    b=None
    if args.cmd=='submit':
        b=c.package(args.dir,args.lab)
        c.require(c.encode(b)==c.source_file(args.dir,'candidate.json'),'稿件或回执变动，须重新 pack')
    req=dict(project=p,action=args.cmd,preferred=getattr(args,'prefer',None),candidate=b,sandbox=args.lab)
    info=preview(req,source)
    c.require(not args.pr or args.fork,'--pr 须搭配 --fork')
    if args.export or args.fork:
        c.require(info['status']=='preview','请求已入库，请改用 sync 或 verify')
        c.require(source.local is None,'离线快照不能导出投稿或推送，须在线复核')
        if args.export:
            folder=args.export
            c.require(folder.is_dir() and folder.resolve()!=args.dir.resolve(),'请指定草稿以外的现有目录')
            file=folder/info['filename']
            with file.open('xb') as f:
                f.write(c.encode(req))
            info.update(status='local_only',file=str(file),target=pr.BRANCH)
        else:
            c.require(args.fork.lower()!=pr.CNB.lower(),'请选择自己的 CNB Fork')
            if args.pr:
                _,actor,_=pr.identity()
                c.require(p['key'].split('/')[0]==actor,'CNB 登录身份与项目不符')
            branch='eh-'+c.digest(c.encode(req))[:24]
            result=git.publish({info['filename']:c.encode(req)},source.state,args.fork,branch)
            info.update(status='fork_uploaded',fork=args.fork,head_sha=result['commit'],branch=branch,
                        next='在 CNB 网页向官方 devkit-104 提交合并请求。')
            if args.pr:
                try:
                    info.update(pr.create(args.fork,branch,result['commit'],req))
                    info['next']='等待维护者复核。'
                except (ValueError,OSError) as e:
                    eh.output(info)
                    raise ValueError('分支已传到自己的 Fork。请先在 CNB 查看 PR 是否已建，再决定是否手工发起。'+str(e)) from None
    eh.output(info)

def review(args):
    c.require(not args.mirror or args.accept,'同步前需先确认审核摘要')
    req,actor,uid,digest,sha=pr.review(args.number,args.lab,args.accept)
    rev,e,status=gh.transact(req,actor,args.lab,bool(args.accept),cnb_owner=uid)
    result=dict(status=status,github_commit=rev,record=e,review_digest=digest,pr_head=sha,
                notice='仅审核数据，不直接合并 CNB 投稿分支。')
    if not args.accept:
        result['request']=req
    else:
        result['next']='已在 GitHub 确认。同步 CNB 快照后通知作者，关闭原 PR，勿合并。'
    eh.output(result)
    if args.mirror:
        try:
            eh.output(mirror.publish(push=True,include_kit=False))
        except (ValueError,OSError,KeyError,TypeError) as e:
            raise ValueError('GitHub 已确认，CNB 同步待核对。只需重试 mirror --push，不重复确认投稿。'+str(e)) from None

def main(argv=None):
    parser=argparse.ArgumentParser(description='史诗英雄 1.04 | 腾讯 CNB 投稿与同步 · 0.2.0')
    parser.add_argument('--lab',action='store_true',help='独立沙盒')
    parser.add_argument('--snapshot',type=Path,help='仅离线核对一个现成的快照')
    sp=parser.add_subparsers(dest='cmd',required=True)
    sp.add_parser('doctor',help='匿名检查 CNB 的主分支、发布标签与开发分支')
    sp.add_parser('status',help='查阅当前 CNB 快照中的预约')
    for name in ['new','reserve','sync','pack','submit']:
        sub=sp.add_parser(name)
        sub.add_argument('dir',type=Path)
        if name=='new':
            sub.add_argument('--account',required=True,help='CNB 登录用户名，大小写按原文，不用昵称')
            sub.add_argument('--module',required=True)
            sub.add_argument('--kind',choices=['change','hero'],required=True)
            sub.add_argument('--channel',choices=['gao','lb'],required=True)
            sub.add_argument('--demo',action='store_true')
        if name=='reserve':
            sub.add_argument('--prefer',type=int)
        if name in ('reserve','submit'):
            group=sub.add_mutually_exclusive_group()
            group.add_argument('--export',type=Path,help='导出单个 JSON 到已有目录，供网页投稿')
            group.add_argument('--fork',help='向自己的 CNB 组织/仓库推送新分支')
            sub.add_argument('--pr',action='store_true',help='另用 CNB_TOKEN 尝试发起官方合并请求')
    for name in ('pull','resume','fetch'):
        sub=sp.add_parser(name)
        if name!='pull':
            sub.add_argument('key')
        sub.add_argument('--out',type=Path,required=True)
        sub.add_argument('--channel',required=True,choices=['gao','lb'])
    sub=sp.add_parser('verify')
    sub.add_argument('file',type=Path)
    sub.add_argument('--remote',action='store_true')
    sub=sp.add_parser('review',help='核验 CNB 合并请求，复核后由维护者确认到 GitHub')
    sub.add_argument('number',type=int)
    sub.add_argument('--accept',metavar='REVIEW_DIGEST')
    sub.add_argument('--mirror',action='store_true',help='确认入库后同步快照')
    sub=sp.add_parser('mirror',help='维护者生成两渠道快照和开发工具包')
    sub.add_argument('--out',type=Path,help='保存到新目录，方便网页上传')
    group=sub.add_mutually_exclusive_group()
    group.add_argument('--push',action='store_true',help='通过 Git 只推送 CNB 开发分支')
    group.add_argument('--dry-run',action='store_true',help='仅调用 Git 推送预检')
    sub.add_argument('--data-only',action='store_true',help='只同步登记表和两渠道稿件')
    args=parser.parse_args(argv)
    src=mirror.Source(args.snapshot)
    if args.snapshot:
        c.require(args.cmd in ('status','verify','fetch','pull','submit','reserve') and not getattr(args,'remote',False),
                  '此命令不可使用离线快照')
    if args.cmd=='doctor':
        info=git.state()
        if info['dev']:
            info['source_commit']=src.snapshot(args.lab)[0]
        eh.output(dict(tool='0.2.0',repo=pr.CNB,mirror_ready=bool(info['dev']),**info))
    elif args.cmd=='mirror':
        c.require(not args.lab,'镜像始终同时携带两张独立表，无需 --lab')
        eh.output(mirror.publish(args.out,args.push,args.dry_run,not args.data_only))
    elif args.cmd=='review':
        review(args)
    elif args.cmd in ('new','reserve','sync','pack','submit'):
        developer(args,src)
    else:
        if args.cmd=='status':
            rev,r=src.snapshot(args.lab)
            eh.output(dict(repository=pr.CNB,branch=pr.BRANCH,source_commit=rev,
                           cnb_commit=src.state['dev'] if src.state else None,sandbox=args.lab,
                           available_for_planning=[n for n in c.POOL if n not in
                               {x['slot'] for x in c.active(r,int(time.time())).values()}],
                           playable_new_slots=[],entries=c.active(r,int(time.time()))))
        else:
            eh.check(args,src)

if __name__=='__main__':
    try:
        main()
    except (ValueError,OSError,KeyError,TypeError,RecursionError,OverflowError,zipfile.BadZipFile) as e:
        print('未完成 ·',e,file=sys.stderr)
        sys.exit(2)
