"""仅在内存里运行的全局提案规则测试。"""

import hashlib
import json
import unittest

if __package__:
    from . import changes
else:
    # Windows 便携版 Python 可能不会自动把脚本目录放进搜索路径。
    import importlib.util
    from pathlib import Path
    _spec = importlib.util.spec_from_file_location("changes", Path(__file__).with_name("changes.py"))
    changes = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(changes)


class TestChanges(unittest.TestCase):
    def setUp(self):
        self.obj, self.files = changes.demo()
        self.patch = self.files["changes.patch"]
        self.rule = self.obj["rules"][0]

    def reject(self, obj, files):
        with self.assertRaises(ValueError):
            changes.validate(obj, files)
        with self.assertRaises(ValueError):
            changes.export(obj, files, None)

    def test_demo_and_export(self):
        self.assertIsNone(changes.validate(self.obj, self.files))
        self.assertEqual(self.patch, (
            b"--- a/review/rules.txt\n+++ b/review/rules.txt\n@@ -1 +1 @@\n"
            b"-ui.demo_preview.sample_count = 1\n+ui.demo_preview.sample_count = 2\n"
        ))
        out = changes.export(self.obj, self.files, None)
        self.assertEqual(out, changes.export(self.obj, {}, None))
        self.assertEqual(out, json.loads(json.dumps(out)))
        self.assertEqual(out["mode"], "review_only")
        self.assertEqual(out["scope"], "dlc_only")
        self.assertEqual(out["change"], self.obj)
        self.assertEqual(out["review"], {
            "filename": "changes.patch", "sha256": hashlib.sha256(self.patch).hexdigest(),
            "text": self.patch.decode("utf-8"),
        })
        out["change"]["rules"][0]["after"] = 999
        self.assertEqual(self.rule["after"], 2)
        self.assertEqual((self.obj, self.files), changes.demo())

    def test_template_fill_and_feature(self):
        obj = changes.template()
        self.reject(obj, {})
        obj.update(kind="feature", title="演示", problem="现有预览缺少开关",
                   proposal="显示模拟标记", rollback="恢复原开关")
        obj["checks"].update(enabled="显示", disabled="隐藏", reload="遵从原选择")
        obj["rules"][0].update(event="demo_preview", parameter="show_marker")
        patch = changes.review_patch(obj)
        self.assertIn(b"-ui.demo_preview.show_marker = false\n", patch)
        self.assertIn(b"+ui.demo_preview.show_marker = true\n", patch)
        changes.validate(obj, {"changes.patch": patch})
        self.assertNotEqual(changes.template(), obj)

    def test_shape(self):
        for bad in [None, False, [], {}, "", 0]:
            self.reject(bad, {})
        for name in self.obj:
            self.reject({k: v for k, v in self.obj.items() if k != name}, {})
        for name in ("slot", "channel", "version", "key", "base", "script", "execute", "specialty", "path"):
            self.reject({**self.obj, name: "x"}, {})
            self.reject({**self.obj, "rules": [{**self.rule, name: "x"}]}, {})
            self.reject({**self.obj, "checks": {**self.obj["checks"], name: "x"}}, {})
        for field, value in [
            ("kind", None), ("kind", "debug"), ("kind", []), ("rules", []),
            ("rules", self.rule), ("rules", [None]), ("rules", [self.rule, self.rule]),
            ("checks", {}), ("checks", []), ("checks", {**self.obj["checks"], "reload": ""}),
        ]:
            self.reject({**self.obj, field: value}, {})

    def test_prose(self):
        for bad in ("", " ", " 空格", "末尾空格 ", "说明\n换行", "空\x00字符", "\ud800",
                    "标记\u202e", "隐\u200b藏", "。", 1, True, {}, None,
                    "改写游戏本体", "下载后执行", "ｈｔｔｐｓ：／／example.invalid",
                    "改特長說明", "改特 长名称", "hero_specialty_name", "HeroSpeciality",
                    "Heroes3.exe", "目标 0xc08000", "script.ps1", "powershell -Command",
                    "python -c", "C:\\game", "a" * 81):
            with self.subTest(bad=repr(bad)):
                self.reject({**self.obj, "title": bad}, {})
        for name in ("problem", "proposal", "rollback"):
            self.reject({**self.obj, name: "修改特长"}, {})
        for name in ("enabled", "disabled", "reload"):
            self.reject({**self.obj, "checks": {**self.obj["checks"], name: "覆盖本体"}}, {})

    def test_targets(self):
        for name, vals in {
            "scope": ["main", "base", "", [], None],
            "event": ["hero_id", "file_write", "event\n", "x.y", "1a", "a_", "A", "a__b", "a" * 49],
            "parameter": ["specialty_description", "hero_slot", "offset", "apply", "script", "../test", "名", False],
        }.items():
            for value in vals:
                self.reject({**self.obj, "rules": [{**self.rule, name: value}]}, {})
        for scope in changes.SCOPES:
            changes.validate({**self.obj, "rules": [{**self.rule, "scope": scope}]}, {})

    def test_value_types_and_noop(self):
        for before, after in [(1, 1), (True, True), (1, False), (True, 2), (1., 2.),
                              ("x", "y"), (None, 2), ([], [1]), ({}, {}),
                              (-(2**31)-1, 1), (1, 2**31)]:
            self.reject({**self.obj, "rules": [{**self.rule, "before": before, "after": after}]}, {})
        self.rule.update(before=-(2**31), after=2**31-1)
        changes.validate(self.obj, {})

    def test_many_rules_and_stale_diff(self):
        rules = [{**self.rule, "parameter": f"demo_{n}"} for n in range(33)]
        self.reject({**self.obj, "rules": rules}, {})
        self.obj["rules"] = rules[:32]
        patch = changes.review_patch(self.obj)
        changes.validate(self.obj, {"changes.patch": patch})
        self.reject(self.obj, self.files)
        self.obj["rules"][0]["after"] = 5
        self.reject(self.obj, {"changes.patch": patch})
        self.obj["rules"][1]["parameter"] = "demo_0"
        self.reject(self.obj, {})

    def test_only_generated_bytes(self):
        for bad in (None, [], (), self.patch, True):
            self.reject(self.obj, bad)
        for name in ("../changes.patch", "./changes.patch", "changes.PATCH",
                     "x/changes.patch", "x\\changes.patch", "changes.patch:extra",
                     "change.json", "extra", "changes.patch ", b"changes.patch", 1):
            self.reject(self.obj, {name: self.patch})
            self.reject(self.obj, {**self.files, name: self.patch})
        for bad in (None, "", self.patch.decode(), bytearray(self.patch), b"MZ", b"",
                    self.patch + b"\n", self.patch.replace(b"\n", b"\r\n"),
                    self.patch.replace(b"review/rules.txt", b"../file"),
                    self.patch.replace(b" = 2", b" = 3")):
            self.reject(self.obj, {"changes.patch": bad})

    def test_slot_not_allowed(self):
        for slot in (False, 0, 1, 229, "none"):
            with self.assertRaises(ValueError):
                changes.export(self.obj, self.files, slot)


if __name__ == "__main__":
    unittest.main()
