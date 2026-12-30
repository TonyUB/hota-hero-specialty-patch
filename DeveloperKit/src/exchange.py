"""史诗英雄 1.04 的预约、冲突检测和隔离候选包。仅处理数据，不写游戏。"""
import base64
import hashlib
import json
import re
import secrets
from pathlib import Path

import changes

POLICY = json.loads(Path(__file__).with_name('policy.json').read_text(encoding='utf8'))
BASE = POLICY['base_sha256']
POOL = tuple(POLICY['candidates'])
assert POOL == tuple(range(247,255)) and POLICY['playable_new_slots']==[]
DAY = 86400
MAX = 196608
SAFE = frozenset(('portrait-small.pcx','portrait-large.pcx','changes.patch'))
def require(condition, reason):
    if not condition:
        raise ValueError(reason)

def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def parse(raw,limit=900000):
    def unique(pairs):
        out = {}
        for k,v in pairs:
            require(k not in out, 'JSON 重复字段 '+str(k)[:70])
            out[k]=v
        return out
    def bad(_):
        raise ValueError('JSON 不允许非有限数')
    require(len(raw)<=limit, '文档超过限制')
    return json.loads(raw.decode('utf-8-sig'),object_pairs_hook=unique,parse_constant=bad)

def schema(obj, keys):
    require(type(obj) is dict and set(obj)==set(keys.split()),'字段不完整或含未允许的字段，预期 '+keys)

def ident(key):
    require(type(key) is str and re.fullmatch('(?:[a-z0-9][a-z0-9-]{0,38}|cnb_[a-f0-9]{32})/[a-z][a-z0-9-]{1,39}',key),'模块名须为小写 GitHub 账号或工具生成的 CNB 标识加 /英文短名，短名可含数字和短横线')
    a,b=key.split('/')
    require(not a.endswith('-') and '--' not in a,'GitHub 账号格式无效')
    require(not any(re.fullmatch(r'con|prn|aux|nul|com[1-9]|lpt[1-9]',s) for s in (a,b)),'项目名不能含有 Windows 保留设备名')
    return key

def project(p):
    schema(p,'key channel kind version base')
    ident(p['key'])
    require(p['channel'] in ('gao','lb'),'只接受 gao、lb 两个渠道')
    require(p['kind'] in ('hero','change'),'只接受 hero 或 change')
    require(type(p['version']) is int and 1<=p['version']<=999999,'版本须为正整数')
    require(p['base']==BASE, '基底指纹不符，请使用最新开发工具')
    return p

def empty():
    return {'schema':1,'base':BASE,'entries':{}}

def validreg(reg):
    schema(reg,'schema base entries')
    require(type(reg['schema']) is int and reg['schema']==1 and reg['base']==BASE and type(reg['entries']) is dict,'基线或预约表已变，请升级工具')
    used=set()
    for k,e in reg['entries'].items():
        ident(k)
        if type(e) is dict and 'owner_id' in e:
            oid=e['owner_id']
            if k.startswith('cnb_'):
                require(type(oid) is str and re.fullmatch('cnb:[a-f0-9]{64}',oid),'CNB 作者标识无效')
            else:
                require(type(oid) is int and oid>0,'GitHub 项目所有人编号无效')
            schema(e,'channel kind slot ticket expires version sha256 owner_id')
        else:
            schema(e,'channel kind slot ticket expires version sha256')
        require(type(e['version']) is int and 0<=e['version']<=999999,'预约表版本异常')
        project(dict(key=k,kind=e['kind'],version=e['version'] or 1,channel=e['channel'],base=BASE))
        n=e['slot']
        if e['kind']=='hero':
            require(type(n) is int and n in POOL and n not in used,'预约表中存在越界或重复英雄号')
            used.add(n)
        else:
            require(n is None,'全局提案不能占用英雄号')
        require(type(e['ticket']) is str and re.fullmatch('[a-f0-9]{24}',e['ticket']),'预约记录标识异常')
        require(type(e['expires']) is int and ((e['version']==0 and e['expires']>0 and e['sha256'] is None) or
                (e['version']>0 and not e['expires'] and type(e['sha256']) is str and re.fullmatch('[0-9a-f]{64}',e['sha256']))),'不一致的预约状态')
    return reg

def active(reg, now):
    validreg(reg)
    return {k:e.copy() for k,e in reg['entries'].items() if not e['expires'] or e['expires']>now}

def allocate(reg,p,preferred,now):
    project(p)
    rows=active(reg,now)
    old=rows.get(p['key'])
    if old:
        require(old['channel']==p['channel'] and old['kind']==p['kind'],'已有项目禁止更换渠道和类型')
        return reg, old
    require(p['version']==1,'新项目从版本 1 开始')
    slot=None
    if p['kind']=='hero':
        require(preferred is None or type(preferred) is int and preferred in POOL,'0–246 已有归属，255 为保留值，仅接受 247–254')
        free=[i for i in POOL if all(e['slot']!=i for e in rows.values())]
        require(free,'候选号已满，不能覆盖已登记的英雄。请联系核心维护者')
        slot=preferred if preferred in free else free[0]
    else:
        require(preferred is None,'全局功能无需指定英雄号')
    e=dict(channel=p['channel'],kind=p['kind'],slot=slot,ticket=secrets.token_hex(12),
           expires=now+POLICY['reserved_days']*DAY,version=0,sha256=None)
    rows[p['key']]=e
    result=validreg({**empty(),'entries':rows})
    require(len(encode(result))<=890000,'登记表超过容量，需维护者扩容')
    return result,e

def lock(p,e):
    return {k:p[k] for k in ('key','channel','kind','base')} | {'slot':e['slot'],'ticket':e['ticket'],'previous':e['sha256']}

def current(reg,p,now):
    project(p)
    e=active(reg,now).get(p['key'])
    require(e and (e['channel'],e['kind'])==(p['channel'],p['kind']),'预约失效或已更换归属。重新 reserve 后按新号制作')
    return e

def allowed(p):
    return {'portrait-small.pcx','portrait-large.pcx'} if p['kind']=='hero' else {'changes.patch'}

def body(p,obj,files,slot,lab):
    project(p)
    require(type(files) is dict and set(files)<=allowed(p) and all(type(b) is bytes and len(b)<=65536 for b in files.values()),'素材不在白名单中或尺寸超限')
    if p['kind']=='hero':
        require(type(slot) is int and slot in POOL,'预约的英雄号无效')
        if lab and obj=={'sandbox':'slot-probe-v1'} and not files:
            return {'test_only':True,'hero_slot':slot,'game_content':False}
        import hero
        return hero.export(obj,files,slot)
    require(slot is None,'修复和全局选项不分配英雄号')
    exported=changes.export(obj,files,None)
    require(lab or not any(r['event']=='demo_preview' for r in obj['rules']),'演示规则仅可用于 --lab')
    return exported

def build(p,receipt,obj,files,lab):
    project(p)
    schema(receipt,'key channel kind base ticket slot previous')
    require(all(p[k]==receipt[k] for k in ('key','channel','kind','base')),'项目与预约不匹配')
    require(type(lab) is bool and type(receipt['ticket']) is str and re.fullmatch('[a-f0-9]{24}',receipt['ticket']),'无效的预约标识')
    previous=receipt['previous']
    require((p['version']==1 and previous is None) or
            (p['version']>1 and type(previous) is str and re.fullmatch('[0-9a-f]{64}',previous)), '前一版本指纹有误，请核对版本和回执')
    definition=body(p,obj,files,receipt['slot'],lab)
    blob={'schema':1,'project':p,'receipt':receipt,'sandbox':lab,'status':'review_only',
          'requires_core_upgrade':p['kind']=='hero','auto_install':False,
          'source':obj,'files':{k:base64.b64encode(b).decode('ascii') for k,b in files.items()},
          'export':definition}
    require(len(encode(blob))<=MAX,'提交数据超过 192 KiB')
    return blob

def verify(blob,lab):
    schema(blob,'schema project receipt sandbox status requires_core_upgrade auto_install source files export')
    require(blob['sandbox'] is lab and type(blob['files']) is dict,'渠道或附件异常')
    require(set(blob['files'])<=SAFE and all(type(t) is str for t in blob['files'].values()),'不接受任意文件')
    files={k:base64.b64decode(b,validate=True) for k,b in blob['files'].items()}
    again=build(blob['project'],blob['receipt'],blob['source'],files,lab)
    require(encode(again)==encode(blob),'候选包校验不通过，禁止手改导出结果')
    return blob

def candidate(reg,blob,now,lab):
    verify(blob,lab)
    p=blob['project']
    e=current(reg,p,now)
    fingerprint=digest(encode(blob))
    if e['version']==p['version'] and e['sha256']==fingerprint:
        return reg
    require(encode(blob['receipt'])==encode(lock(p,e)),'第二次核对失败。预约或基线已变，请重新 reserve / sync 并复核源码')
    require(p['version']==e['version']+1,'版本冲突，请先获取当前稿，在其基础上修改并递增版本')
    rows=active(reg,now)
    rows[p['key']].update(version=p['version'],sha256=fingerprint,expires=0)
    return validreg({**empty(),'entries':rows})

def location(key,e):
    return 'candidates/{}/{}/v{:06d}.json'.format(e['channel'],ident(key),e['version'])

def verify_remote(raw,key,e,lab):
    validreg({**empty(),'entries':{key:e}})
    require(digest(raw)==e['sha256'],'候选文件指纹与登记表不同')
    b=verify(parse(raw),lab)
    p=b['project']
    require((p['key'],p['version'],p['kind'],p['channel'],b['receipt']['ticket'],b['receipt']['slot'])==
            (key,e['version'],e['kind'],e['channel'],e['ticket'],e['slot']),'候选数据与预约记录不一致')
    return b

def source_file(folder,name):
    p=folder/name
    require(not p.is_symlink() and p.is_file() and p.resolve().parent==folder.resolve() and p.stat().st_size<=MAX, '文件不存在、链接或过大 '+name)
    return p.read_bytes()

def read_json(folder,name):
    return parse(source_file(folder,name))

def local_mode(folder,lab):
    marker=folder/'sandbox.json'
    require(marker.exists()==lab and (not lab or encode(read_json(folder,'sandbox.json'))==encode({'sandbox':True})),
            '本地项目与 --lab 模式不符，请核对目录和开关')
    
def package(folder,lab):
    local_mode(folder,lab)
    p=project(read_json(folder,'project.json'))
    names=allowed(p)
    obj=read_json(folder,p['kind']+'.json')
    extras=set(x.name for x in folder.iterdir())-names-({'sandbox.json'} if lab else set())-{'project.json','receipt.json',p['kind']+'.json','candidate.json'}
    require(not extras, '请从提交目录移走额外文件，禁止整目录上传 '+str(sorted(extras))[:120])
    files={n:source_file(folder,n) for n in names if (folder/n).exists()}
    return build(p,read_json(folder,'receipt.json'),obj,files,lab)
