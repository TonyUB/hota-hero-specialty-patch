"""CNB 投稿与审核。只访问 api.cnb.cool，不跟随重定向，不执行请求中的内容。"""
import base64
import binascii
import hmac
import http.client
import os
import re
from urllib.parse import quote

import exchange as core
import remote

CNB = 'HOTA-EpicHeroes/hota-hero-specialty-patch'
BRANCH = 'devkit-104'
_PULLS = '/' + CNB + '/-/pulls'
_FILENAME = r'eh-[a-f0-9]{64}\.json'
require = core.require


def _api(path, data=None):
    """HTTPSConnection 不会跟随重定向。错误信息不含头部、响应体或令牌。"""
    token = os.environ.get('CNB_TOKEN', '')
    require(re.fullmatch(r'[!-~]+', token), '请在本机设置 CNB_TOKEN，不要把令牌发到聊天里。')
    headers = {'Authorization': 'Bearer ' + token, 'Accept': 'application/json',
               'User-Agent': 'EpicHeroes-CNB-Devkit'}
    body = None
    if data is not None:
        require(path == _PULLS, '只允许在指定仓库创建 PR')
        headers['Content-Type'] = 'application/json'
        body = core.encode(data)
    conn = http.client.HTTPSConnection('api.cnb.cool', timeout=30)
    try:
        conn.request('GET' if body is None else 'POST', path, body=body, headers=headers)
        response = conn.getresponse()
        status = response.status
        require(status == (200 if body is None else 201),
                f'CNB 接口返回 HTTP {status}。请核对仓库路径、账号权限和令牌范围。')
        raw = response.read(900001)
    except (OSError, http.client.HTTPException):
        raise ValueError('无法完成 CNB 请求。如已尝试建 PR，请先到网页确认结果再重试。') from None
    finally:
        conn.close()
    try:
        return core.parse(raw)
    except (ValueError, RecursionError):
        raise ValueError('CNB 返回的数据无效或过大。请检查网页上的 PR 状态。') from None


def _part(value):
    require(type(value) is str and 0 < len(value) <= 255 and value not in ('.', '..')
            and all(ch.isalnum() or ch in '._-' for ch in value), '请核对 CNB 路径或用户名')
    return quote(value, safe='')


def _repo(path):
    require(type(path) is str and '/' in path and len(path) <= 512, '请使用组织路径/仓库名')
    return '/' + '/'.join(_part(seg) for seg in path.split('/')) + '/-/git/'


def _sha(value):
    require(type(value) is str and re.fullmatch('[0-9a-f]{40}', value), 'CNB 提交号无效')
    return value


def _number(number):
    require(type(number) in (str, int) and re.fullmatch('[1-9][0-9]{0,18}', str(number)), 'PR 编号无效')
    return str(number)


def namespace(username):
    _part(username)
    return 'cnb_' + core.digest(username.encode('utf8'))[:32]


def filename(req):
    return 'eh-' + core.digest(core.encode(req)) + '.json'


def _account(profile):
    require(type(profile) is dict and profile.get('freeze', False) is False and
            profile.get('locked', False) is False, 'CNB 账号不可用')
    name = profile.get('username')
    actor = namespace(name)
    uid = profile.get('id')
    require((type(uid) is str and uid.strip() == uid and uid and uid.isprintable()) or
            (type(uid) is int and uid > 0), '无法核对 CNB 账号唯一编号')
    return name, actor, 'cnb:' + core.digest(str(uid).encode())


def identity():
    return _account(_api('/user'))


def _branch(ref):
    require(type(ref) is str and 0 < len(ref) <= 1024, 'CNB 分支名称无效')
    return ref.removeprefix('refs/heads/')


def _info(pr):
    """只信 CNB 的作者字段和仓库、分支信息，不能从组织路径推断用户名。"""
    require(type(pr) is dict and pr.get('state') == 'open' and
            all(pr.get(k, False) is False for k in ('is_wip', 'is_merged', 'ban')),
            '只接受仍处于开放状态的非草稿 PR')
    a, b, h = (pr.get(k) for k in ('author', 'base', 'head'))
    require(type(a) is dict and a.get('is_npc', False) is False and
            a.get('freeze', False) is False, '无法核对 PR 作者')
    require(all(type(ref) is dict and type(ref.get('repo')) is dict for ref in (b, h)),
            'PR 仓库信息不完整')
    require(b['repo'].get('path') == CNB and _branch(b.get('ref')) == BRANCH,
            'PR 必须发往指定仓库的开发分支')
    name = a.get('username')
    _part(name)
    fork = h['repo'].get('path')
    _repo(fork)
    return dict(number=_number(pr.get('number')), username=name, base=CNB, target=BRANCH,
                base_sha=_sha(b.get('sha')), fork=fork, branch=_branch(h.get('ref')),
                sha=_sha(h.get('sha')), fork_id=h['repo'].get('id'), repo_id=b['repo'].get('id'))


def _check(req, actor, lab):
    require(type(lab) is bool, '请求环境无效')
    p = remote.check_request(req, actor, lab)
    pref = req['preferred']
    require(pref is None or (p['kind'] == 'hero' and type(pref) is int and pref in core.POOL),
            '偏好编号不符合当前规则')
    return p


def create(fork, branch, sha, req):
    """开发者先推请求分支。本函数仅核对身份与提交并建立待审核的 PR。"""
    name, actor, _ = identity()
    p = _check(req, actor, req.get('sandbox'))
    root = _repo(fork)
    _sha(sha)
    require(_branch(branch) == branch, '建 PR 时须填写源分支短名')
    for part in branch.split('/'):
        _part(part)
    ref = _api(root + 'branches/' + quote(branch, safe=''))
    require(type(ref) is dict and ref.get('name') == branch and
            type(ref.get('commit')) is dict and ref['commit'].get('sha') == sha,
            '源分支提交已变化，请重新核对')
    form = dict(head_repo=fork, head=branch, base=BRANCH,
                title='[DLC] ' + req['action'] + ' ' + p['key'],
                body='请维护者用开发工具审核这份数据，处理后关闭 PR。请勿直接合并。')
    created = _info(_api(_PULLS, form))
    require((created['username'], created['fork'], created['branch'], created['sha']) ==
            (name, fork, branch, sha), 'CNB 已响应，PR 信息与预期不符，请去网页核实')
    n = created['number']
    return dict(status='pending_review', pr=f'https://cnb.cool/{CNB}/-/pulls/{n}',
                number=int(n), head_sha=sha, slot_confirmed=False)


def _read(meta, path):
    # 按不可变的提交号取原件，不读取返回的任意 raw_url 或下载链接。
    row = _api(_repo(meta['fork']) + 'contents/' + path + '?ref=' + meta['sha'])
    require(type(row) is dict and row.get('type') == 'blob' and row.get('path') == path and
            row.get('encoding') == 'base64' and type(row.get('content')) is str and
            type(row.get('size')) is int and 0 < row['size'] <= 300000, 'CNB 请求文件格式不符')
    try:
        raw = base64.b64decode(row['content'].replace('\n', '').replace('\r', ''), validate=True)
    except (ValueError, binascii.Error):
        raise ValueError('CNB 文件编码异常') from None
    require(len(raw) == row['size'], 'CNB 请求文件长度不符')
    req = core.parse(raw)
    require(filename(req) == path, '请求文件名与数据指纹不一致')
    return req, core.digest(raw)


def review(number, lab, expected=None):
    """复核时重新读取完整请求。确认码绑定账号、目标、PR、源提交及文件字节。"""
    n = _number(number)
    url = _PULLS + '/' + n
    meta = _info(_api(url))
    require(meta['number'] == n, 'CNB 返回的 PR 编号不符')
    username = meta['username']
    name, actor, owner_id = _account(_api('/users/' + _part(username)))
    require(name == username, 'CNB 账号与 PR 作者不一致')
    files = _api(url + '/files')
    require(type(files) is list and len(files) == 1 and type(files[0]) is dict and
            files[0].get('status') == 'add', 'PR 只能新增一份根目录请求文件')
    path = files[0].get('filename')
    require(type(path) is str and re.fullmatch(_FILENAME, path), '请求文件名不符合规范')
    req, raw_sha = _read(meta, path)
    _check(req, actor, lab)
    require(_info(_api(url)) == meta, 'PR 在读取期间有变动，请重新审核')
    digest = core.digest(core.encode(dict(pr=meta, actor=actor, owner_id=owner_id,
                                         file=path, sha256=raw_sha, sandbox=lab)))
    if expected is not None:
        require(type(expected) is str and re.fullmatch('[0-9a-f]{64}', expected) and
                hmac.compare_digest(expected, digest), '确认码不符，请重新核对本次 CNB 投稿')
    return req, actor, owner_id, digest, meta['sha']
