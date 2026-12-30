"""老高和 LB 两个独立渠道共用的全局更新与修复提案，Python 3.10+。

把 template() 返回值填好，保存为 UTF-8 的 change.json。kind 可用 feature 或
fix。problem 说明现状或复现步骤，proposal 说明改动，rollback 说明如何撤回。
checks 中分别写开启此渠道、关闭此渠道和重读存档时的预期结果。

每条规则由 scope、event 和 parameter 定位。scope 见 SCOPES，其余两项使用
小写英文标识符，例如 round_start 和 preview_count。before 与 after 均为布尔值
或均为有符号 32 位整数。新增行为可写 false 到 true，详细条件写入 proposal。
外层负责渠道、基底、版本和占位。本模块不接受英雄槽位。

除 change.json 外不必上传附件。若要同时提交可读差异，附件必须命名为
changes.patch，内容原样使用 review_patch(obj) 返回的字节。差异两端是仅供
对照的虚拟清单。没有执行、下载、写入游戏或自动应用差异的入口。提交后仍需
维护者核对文字、原值、兼容性与回归结果。demo() 提供独立的演示数据。
"""

from __future__ import annotations

import copy
import difflib
import hashlib
import json
import re
import unicodedata

SCOPES = (
    "battle", "map", "town", "hero", "creature", "artifact", "spell",
    "recruitment", "options", "save", "ui", "other",
)
_PATCH = "changes.patch"
_FIELDS = {"kind", "title", "problem", "proposal", "rules", "checks", "rollback"}
_RULE = {"scope", "event", "parameter", "before", "after"}
_CHECKS = ("enabled", "disabled", "reload")
_IDENTIFIER = re.compile(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*")
_RESERVED = frozenset(
    "base channel slot version key hero_id global_id executable command apply "
    "dll script download shell address path offset opcode file url exec run".split()
)
# 这里只做内容筛查。安全边界是固定的数据结构、虚拟差异和人工审查。
_FORBIDDEN = re.compile(
    r"特[长長]|专精文本|專精文本|speciali?t(?:y|ies)|herospec"
    r"|(?:修改|覆盖|替换|写入|写回|改写)(?:游戏)?(?:本体|主程序|基础包|基底)"
    r"|(?:下载|联网)(?:后|并|再|直接|自动|立即)*(?:执行|运行)"
    r"|powershell|invokewebrequest|shellexecute|writeprocessmemory"
)
_BAD_TEXT = re.compile(
    r"[/\\]{2}|\\|[<>{}\[\]\x60$|&]|(?:https?|file|ftp|data|javascript):"
    r"|\.\.|(?:\.(?:exe|dll|ini|lod|dat|bat|cmd|ps1|vbs|sh|py|js|zip|7z)\b)"
    r"|0x[0-9a-f]{5,}|\b(?:curl|wget|cmd|powershell|python[0-9]*|exec|eval)\b",
    flags=re.ASCII,
)


def template() -> dict:
    """空白项须填写。可复制 rules 中的对象增加规则。"""
    return {
        "kind": "fix",
        "title": "",
        "problem": "",
        "proposal": "",
        "rules": [{
            "scope": "ui", "event": "", "parameter": "",
            "before": False, "after": True,
        }],
        "checks": {name: "" for name in _CHECKS},
        "rollback": "",
    }


def _fields(value, expected, label: str) -> None:
    if (type(value) is not dict or any(type(k) is not str for k in value)
            or value.keys() != set(expected)):
        raise ValueError(f"{label} 只接受并要求这些字段 — {', '.join(sorted(expected))}")


def _text(value, label: str, limit: int) -> None:
    if (type(value) is not str or not 1 <= len(value) <= limit
            or not value.isprintable() or value != value.strip()):
        raise ValueError(f"{label} 需要 1 至 {limit} 个单行可见字符，首尾不留空格")
    norm = unicodedata.normalize("NFKC", value).casefold()
    compact = "".join(c for c in norm if c.isalnum())
    if not compact or _FORBIDDEN.search(compact) or _BAD_TEXT.search(norm):
        raise ValueError(f"{label} 仅接受说明或规则标识，不接受特长文字、程序或文件操作")


def _identifier(value, label: str) -> None:
    _text(value, label, 48)
    if (not _IDENTIFIER.fullmatch(value) or value in _RESERVED
            or any(part in _RESERVED for part in value.split("_"))):
        raise ValueError(f"{label} 需要以小写字母开头的规则标识，可使用数字和单下划线")


def _check_object(obj) -> None:
    _fields(obj, _FIELDS, "change.json")
    if type(obj["kind"]) is not str or obj["kind"] not in ("feature", "fix"):
        raise ValueError("kind 只能为 feature 或 fix")
    for name, limit in (("title", 80), ("problem", 600), ("proposal", 1000), ("rollback", 300)):
        _text(obj[name], name, limit)
    checks = obj["checks"]
    _fields(checks, _CHECKS, "checks")
    for name in _CHECKS:
        _text(checks[name], f"checks.{name}", 300)
    rules = obj["rules"]
    if type(rules) is not list or not 1 <= len(rules) <= 32:
        raise ValueError("rules 需要包含 1 至 32 条规则")
    seen = set()
    for i, rule in enumerate(rules):
        label = f"rules[{i}]"
        _fields(rule, _RULE, label)
        if type(rule["scope"]) is not str or rule["scope"] not in SCOPES:
            raise ValueError(f"{label}.scope 可选值为 {', '.join(SCOPES)}")
        for name in ("event", "parameter"):
            _identifier(rule[name], f"{label}.{name}")
        target = (rule["scope"], rule["event"], rule["parameter"])
        if target in seen:
            raise ValueError(f"{label} 与前面的规则重复或冲突")
        seen.add(target)
        a, b = rule["before"], rule["after"]
        if (type(a) not in (int, bool) or type(a) is not type(b)
                or not -(2**31) <= a < 2**31 or not -(2**31) <= b < 2**31 or a == b):
            raise ValueError(f"{label} 的前后值须不同，且同为布尔值或同为有符号 32 位整数")


def _diff(obj: dict) -> bytes:
    # 只对照一个固定名称的虚拟文本表，不复制外部文件名、路径或补丁指令。
    def lines(side):
        return [
            f"{r['scope']}.{r['event']}.{r['parameter']} = {json.dumps(r[side])}\n"
            for r in obj["rules"]
        ]
    diff = difflib.unified_diff(lines("before"), lines("after"),
                                "a/review/rules.txt", "b/review/rules.txt")
    return "".join(diff).encode("utf-8")


def review_patch(obj: dict) -> bytes:
    """由已填完的 change.json 生成可选附件，使用 UTF-8 和 LF 换行。"""
    _check_object(obj)
    return _diff(obj)


def validate(obj: dict, files: dict[str, bytes]) -> None:
    """外层需在读入 JSON 时拒绝重复键，在解包前拒绝重复或越界文件名。"""
    _check_object(obj)
    if (type(files) is not dict or len(files) > 1
            or any(type(name) is not str or name != _PATCH for name in files)):
        raise ValueError("唯一可选附件为根目录下的 changes.patch")
    if files and (type(files[_PATCH]) is not bytes or files[_PATCH] != _diff(obj)):
        raise ValueError("changes.patch 与规则差异不符，请使用 review_patch(obj) 重新生成")


def export(obj: dict, files: dict[str, bytes], slot: int | None) -> dict:
    """返回单独的 JSON 审查材料，未提供差异时自动生成。"""
    if slot is not None:
        raise ValueError("全局功能提案不占用英雄槽位")
    validate(obj, files)
    patch = _diff(obj)
    return {
        "mode": "review_only",
        "scope": "dlc_only",
        "change": copy.deepcopy(obj),
        "review": {
            "filename": _PATCH,
            "sha256": hashlib.sha256(patch).hexdigest(),
            "text": patch.decode("utf-8"),
        },
    }


def demo() -> tuple[dict, dict[str, bytes]]:
    """只对虚构预览计数做差异审查，测试完即可丢弃。"""
    obj = {
        "kind": "fix",
        "title": "流程演示 · 校对模拟预览计数",
        "problem": "模拟数据有两行，示例预览只计入了第一行。",
        "proposal": "仅对示例数据计入第二行，用于验证提交流程，不接入游戏。",
        "rules": [{
            "scope": "ui", "event": "demo_preview", "parameter": "sample_count",
            "before": 1, "after": 2,
        }],
        "checks": {
            "enabled": "示例预览计数为 2。",
            "disabled": "关闭当前渠道后，示例预览仍为 1。",
            "reload": "重读示例时保留原有开关，其他渠道的计数保持原值。",
        },
        "rollback": "丢弃本演示提案，保留原有的示例数据。",
    }
    return obj, {_PATCH: review_patch(obj)}
