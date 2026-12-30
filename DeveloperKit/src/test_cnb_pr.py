"""CNB 投稿离线模拟。所有 HTTP 与令牌读取均被模拟，无任何远端操作。"""
import base64
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cnb_pr as c
import exchange as core

USER = 'cnb.dsKfrueqBaA'
ACTOR = 'cnb_' + sha256(USER.encode()).hexdigest()[:32]
FORK = 'contributor-group/subgroup/patch'
BRANCH = 'eh-reserve-104'
COMMIT = 'd' * 40
ROOT = '/' + c.CNB + '/-/pulls'
PR = ROOT + '/42'
GIT = '/' + FORK + '/-/git/'


def ref(repo, branch, sha):
    return dict(ref='refs/heads/' + branch, sha=sha, repo=dict(path=repo, id='id-' + repo))


class PullRequest(unittest.TestCase):
    def setUp(self):
        self.me = {'id': 'user-id-37', 'username': USER, 'nickname': 'another-account'}
        self.pr = dict(number='42', state='open', is_wip=False, is_merged=False, ban=False,
                       author=dict(username=USER, nickname='Ignore', is_npc=False),
                       head=ref(FORK, BRANCH, COMMIT), base=ref(c.CNB, c.BRANCH, 'b' * 40))
        p = dict(key=ACTOR + '/forest-rider', kind='hero', version=1, channel='lb', base=core.BASE)
        self.req = dict(project=p, sandbox=True, action='reserve', preferred=247, candidate=None)
        self.mount()
        self.branch = dict(name=BRANCH, commit=dict(sha=COMMIT))
        self.post = []
        self.mock = patch.object(c, '_api', side_effect=self.api).start()
        self.addCleanup(patch.stopall)

    def mount(self):
        raw = core.encode(self.req)
        name = c.filename(self.req)
        self.files = [dict(filename=name, status='add', raw_url='https://invalid.invalid/not-used')]
        self.content = dict(type='blob', path=name, size=len(raw), encoding='base64',
                            content=base64.encodebytes(raw).decode())

    def api(self, path, payload=None):
        if payload is not None:
            self.assertEqual(path, ROOT)
            self.post.append(payload)
            return deepcopy(self.pr)
        if path == '/user' or path == '/users/' + USER:
            return self.me.copy()
        if path == GIT + 'branches/' + BRANCH:
            return deepcopy(self.branch)
        if path == PR:
            return deepcopy(self.pr)
        if path == PR + '/files':
            return deepcopy(self.files)
        if path == GIT + 'contents/' + self.content['path'] + '?ref=' + COMMIT:
            return self.content.copy()
        self.fail('未预期的 API 路径 ' + path)

    def test_names(self):
        self.assertEqual(c.namespace(USER), ACTOR)
        self.assertNotEqual(c.namespace(USER.swapcase()), ACTOR)
        self.assertEqual(c.filename(self.req), 'eh-' + sha256(core.encode(self.req)).hexdigest() + '.json')
        self.assertEqual(c.identity(), (USER, ACTOR, 'cnb:' + sha256(b'user-id-37').hexdigest()))

    def test_create(self):
        pending = c.create(FORK, BRANCH, COMMIT, self.req)
        self.assertFalse(pending['slot_confirmed'])
        self.assertEqual((pending['number'], pending['head_sha']), (42, COMMIT))
        self.assertEqual(len(self.post), 1)
        form = self.post[0]
        self.assertEqual((form['head_repo'], form['head'], form['base']), (FORK, BRANCH, c.BRANCH))
        self.assertEqual(set(form), {'head_repo', 'head', 'base', 'title', 'body'})

    def test_create_rejects_before_post(self):
        for fork, branch, sha in [(FORK, BRANCH, 'e' * 40), ('../x', BRANCH, COMMIT),
                                  (FORK, 'pr?x', COMMIT), (FORK, BRANCH, 'a')]:
            with self.assertRaises(ValueError):
                c.create(fork, branch, sha, self.req)
        self.me['username'] = USER.lower()
        with self.assertRaises(ValueError):
            c.create(FORK, BRANCH, COMMIT, self.req)
        self.assertFalse(self.post)

    def test_review_accept_pin(self):
        req, actor, owner, pin, head = c.review(42, True)
        self.assertEqual((USER, actor, owner), c.identity())
        self.assertEqual((req, head), (self.req, COMMIT))
        self.assertRegex(pin, '^[0-9a-f]{64}$')
        self.assertEqual(c.review('42', True, pin)[3], pin)
        with self.assertRaises(ValueError):
            c.review(42, False)
        with self.assertRaises(ValueError):
            c.review(42, True, COMMIT)
        self.me['id'] = 'replacement-account'
        with self.assertRaises(ValueError):
            c.review(42, True, pin)
        self.assertFalse(self.post)

    def test_submit(self):
        p = self.req['project']
        receipt = core.lock(p, dict(slot=247, ticket='b' * 24, sha256=None))
        candidate = core.build(p, receipt, {'sandbox': 'slot-probe-v1'}, {}, True)
        self.req.update(action='submit', preferred=None, candidate=candidate)
        self.mount()
        self.assertEqual(c.review(42, True)[0]['candidate'], candidate)
        candidate['auto_install'] = True
        self.mount()
        with self.assertRaises(ValueError):
            c.review(42, True)

    def test_review_rechecks_head(self):
        original = deepcopy(self.pr)
        changed = deepcopy(self.pr)
        changed['head']['sha'] = 'f' * 40
        self.mock.side_effect = [original, self.me, self.files, self.content, changed]
        with self.assertRaises(ValueError):
            c.review(42, True)

    def test_review_invalid_metadata(self):
        for key, value in [('state', 'closed'), ('is_wip', True), ('is_merged', True), ('ban', True),
                           ('number', 43), ('base', ref(c.CNB, 'main', 'c'*40)),
                           ('base', ref('another/repo', c.BRANCH, 'b'*40)),
                           ('author', dict(username=USER, is_npc=True)), ('author', dict(nickname=USER))]:
            with self.subTest(key=key), patch.dict(self.pr, {key: value}), self.assertRaises(ValueError):
                c.review(42, True)
        self.me['username'] = 'wrong'
        with self.assertRaises(ValueError):
            c.review(42, True)

    def test_review_invalid_file(self):
        orig = self.files[0]
        for invalid in ([], [orig, orig], [dict(orig, status='modify')], [dict(orig, status='added')],
                        [dict(orig, filename='../' + orig['filename'])]):
            self.files = invalid
            with self.assertRaises(ValueError):
                c.review(42, True)
        self.files = [orig]
        for fields in [dict(size=0), dict(size=1), dict(type='lfs'), dict(content='!!')]:
            with patch.dict(self.content, fields), self.assertRaises(ValueError):
                c.review(42, True)
        self.req['preferred'] = 248
        self.mount()
        self.files = [orig]
        self.content['path'] = orig['filename']
        with self.assertRaises(ValueError):
            c.review(42, True)


class Connection(unittest.TestCase):
    def test_no_token(self):
        with patch.object(c, 'os', environ={}), patch.object(c.http.client, 'HTTPSConnection') as net:
            with self.assertRaises(ValueError):
                c.identity()
            net.assert_not_called()

    def test_no_redirect_or_secret(self):
        with patch.object(c, 'os', environ={'CNB_TOKEN': 'offline-test'}), \
             patch.object(c.http.client, 'HTTPSConnection') as net:
            conn = net.return_value
            conn.getresponse.return_value.status = 307
            with self.assertRaises(ValueError) as cm:
                c.identity()
            self.assertNotIn('offline-test', str(cm.exception))
            net.assert_called_once_with('api.cnb.cool', timeout=30)
            self.assertEqual(conn.request.call_count, 1)
            self.assertEqual(conn.request.call_args.args, ('GET', '/user'))
            conn.close.assert_called_once()

    def test_post_transport(self):
        with patch.object(c, 'os', environ={'CNB_TOKEN': 'offline-test'}), \
             patch.object(c.http.client, 'HTTPSConnection') as net:
            conn = net.return_value
            conn.getresponse.return_value = Mock(status=201)
            conn.getresponse.return_value.read.return_value = b'{"number":"1"}'
            self.assertEqual(c._api(ROOT, {'body': '测试'}), {'number': '1'})
            self.assertEqual(conn.request.call_args.args, ('POST', ROOT))
            self.assertEqual(conn.request.call_args.kwargs['body'], core.encode({'body': '测试'}))
            with self.assertRaises(ValueError):
                c._api('/user', {'body': '测试'})


if __name__ == '__main__':
    unittest.main()
