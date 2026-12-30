"""Dual104 普通兵种特长英雄。只校验、导出维护者审阅数据，不读写游戏。

所有上限是本工具的保守输入范围。特长的三段文本均原样传递，不拼接、
润色或补齐。授权声明只能核对一致性，事件真实性、授权人身份及本次
使用范围由维护者对照原始记录复核。导出结果不能自动装入现有游戏。
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import re
import struct

PORTRAITS = {
    "portrait-small.pcx": ("HCS", 48, 32),
    "portrait-large.pcx": ("HCL", 58, 64),
}
# 已在 Dual104 HDAT 的英雄行出现的种族值。未收录的值另行核对。
RACE_IDS = frozenset({0, 1, 3, 4, 5, 6, 7, 9, 11, 12, 13, 17, 18, 19, 20, 21, 23, 24, 25, 26})
# 原版留空、战争机器、城防设施、专属或扩展兵种均不作普通起始兵使用。
CREATURE_IDS = frozenset(range(200)) - {122, 124, 126, 128, 145, 146, 147, 148, 149, 150, 152}
GBK_LIMITS = {"name": 12, "biography": 512, "specialty.name": 24,
              "specialty.short": 64, "specialty.description": 768}
AUTH_STATEMENT = "本人明确授权本次为「{hero}」使用下列特长名称、短说明和完整说明原文。"
_FIXTURE = "OFFTEST_"
_SPEC_FIELDS = ("name", "short", "description")


def template() -> dict:
    """创建全新未授权草稿。可用一至两项辅助技能、一至三队起始兵。"""
    return {
        "schema": "hero.v1", "mode": "submission",
        "name": "", "biography": "", "gender": None, "race_id": None,
        "faction": None, "class_id": None,
        "skills": [{"skill_id": None, "level": None}],
        "army": [{"creature_id": None, "min": None, "max": None}],
        "spell_id": None,
        "specialty": {"kind": "creature", "creature_id": None,
                      "name": "", "short": "", "description": ""},
        "authorization": {"event_id": "", "statement": "", "hero_name": "",
                          "name": "", "short": "", "description": ""},
    }


def _check(ok: bool, msg: str) -> None:
    if not ok:
        raise ValueError(msg)


def _fields(data, keys, label):
    _check(type(data) is dict and all(type(k) is str for k in data)
           and set(data) == set(keys), f"{label} 必须且只能含有 {', '.join(keys)}")


def _int(n, lo, hi, label):
    _check(type(n) is int and lo <= n <= hi, f"{label} 必须是 {lo} 至 {hi} 的整数")


def _text(s, label):
    cap = GBK_LIMITS[label]
    _check(type(s) is str and 1 <= len(s) <= cap and s == s.strip(),
           f"{label} 必须非空、无首尾空白，且不超过 {cap} 个 GBK 字节")
    multiline = label in {"biography", "specialty.description"}
    _check(all(c.isprintable() or (multiline and c == "\n") for c in s),
           f"{label} 有非法控制字符或换行，请核对原文")
    if label != "specialty.description":
        _check(not (set(s) & {"{", "}"}), f"{label} 不接受花括号")
    else:
        _check(re.fullmatch(r"(?:[^{}]|\{[^{}\n]+\})*", s) is not None,
               f"{label} 的游戏高亮花括号不匹配")
    try:
        b = s.encode("gbk")
        _check(b.decode("gbk") == s and len(b) <= cap,
               f"{label} 要求可原样往返 GBK 且最多 {cap} 字节")
    except UnicodeError as exc:
        raise ValueError(f"{label} 无法原样编码为 GBK") from exc


def _creature(cid, label):
    _check(type(cid) is int and cid in CREATURE_IDS,
           f"{label} 必须为普通兵种，编号 0 至 199，排除 122、124、126、128、145 至 150、152")


def _pcx(data, name):
    """按 Dual104 的 36 个 PCX 实物逐行核对。限制输入及解码量，不分配位图。"""
    _, width, height = PORTRAITS[name]
    palette = 769
    _check(type(data) is bytes and 128 + palette < len(data) <= 128 + 2 * width * height + palette,
           f"{name} 需为完整且大小合理的 PCX 字节串")
    _check(data[:4] == b"\x0a\x05\x01\x08" and data[65] == 1,
           f"{name} 要求 PCX v5、RLE、单平面、8 位索引色")
    _check(struct.unpack_from("<4H", data, 4) == (0, 0, width-1, height-1)
           and struct.unpack_from("<H", data, 66)[0] == width,
           f"{name} 要求 {width}×{height}、零原点、每行 {width} 字节")
    end = len(data) - palette
    _check(data[end] == 12, f"{name} 缺少 256 色 RGB 调色板")
    pos = 128
    for row in range(height):
        remain = width
        while remain:
            _check(pos < end, f"{name} 第 {row+1} 行提前截断")
            marker = data[pos]
            pos += 1
            run = 1
            if marker >= 192:
                run = marker & 63
                _check(0 < run <= remain and pos < end, f"{name} 第 {row+1} 行 RLE 无效或越界")
                pos += 1
            remain -= run
    _check(pos == end, f"{name} 像素数据之后存在多余内容")


def _authorization(obj, fixture):
    auth = obj["authorization"]
    _fields(auth, template()["authorization"], "authorization")
    _check(all(type(v) is str for v in auth.values()), "授权凭据各项必须是文本")
    ref = auth["event_id"]
    _check(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{5,127}", ref) is not None,
           "必须填写本次真实授权事件的可复核编号（6 至 128 个 ASCII 字符）")
    spec = obj["specialty"]
    _check(auth["hero_name"] == obj["name"] and all(auth[k] == spec[k] for k in _SPEC_FIELDS),
           "英雄名或特长三段文字与本次授权原文不一致，须重新取得授权")
    markers = [s.startswith(_FIXTURE) for s in (ref, obj["name"], obj["biography"],
                                                *(spec[k] for k in _SPEC_FIELDS))]
    if fixture:
        _check(all(markers) and auth["statement"] == "OFFLINE_TEST_ONLY",
               "离线夹具仅允许无实际特长文字的测试标记")
    else:
        _check(not any(markers), "不接受离线测试夹具")
        _check(auth["statement"] == AUTH_STATEMENT.format(hero=obj["name"]),
               "缺少本次明确授权，请由本人核准并提供完整声明，AI 不得代签")


def validate(obj: dict, files: dict[str, bytes], *, allow_fixture: bool = False) -> None:
    """只接收已解码的 JSON 对象及两个精确相对文件名。线上不传 allow_fixture。"""
    _fields(obj, template(), "hero.json")
    _check(obj["schema"] == "hero.v1" and type(obj["schema"]) is str, "不支持的英雄模板版本")
    _check(type(obj["mode"]) is str and (obj["mode"] == "submission" or
           (allow_fixture is True and obj["mode"] == "fixture")), "线上只允许 submission 模式")
    _text(obj["name"], "name")
    _text(obj["biography"], "biography")
    _int(obj["gender"], 0, 1, "gender")
    _check(type(obj["race_id"]) is int and obj["race_id"] in RACE_IDS,
           f"race_id 应取 {sorted(RACE_IDS)} 中的整数")
    _int(obj["faction"], 0, 11, "faction")
    _int(obj["class_id"], 0, 23, "class_id")
    _check(obj["class_id"] // 2 == obj["faction"], "class_id 与 faction 不符")
    if obj["spell_id"] is not None:
        _int(obj["spell_id"], 0, 69, "spell_id")
    skills = obj["skills"]
    _check(type(skills) is list and 1 <= len(skills) <= 2, "需 1 至 2 项辅助技能")
    learned = set()
    for i, skill in enumerate(skills):
        path = f"skills[{i}]"
        _fields(skill, ("skill_id", "level"), path)
        _int(skill["skill_id"], 0, 29, path+".skill_id")
        _int(skill["level"], 1, 3, path+".level")
        _check(skill["skill_id"] not in learned, "辅助技能不得重复")
        learned.add(skill["skill_id"])
    army = obj["army"]
    _check(type(army) is list and 1 <= len(army) <= 3, "需 1 至 3 队起始部队")
    for i, stack in enumerate(army):
        path = f"army[{i}]"
        _fields(stack, ("creature_id", "min", "max"), path)
        _creature(stack["creature_id"], path+".creature_id")
        _int(stack["min"], 1, 99, path+".min")
        _int(stack["max"], stack["min"], 99, path+".max")
    spec = obj["specialty"]
    _fields(spec, template()["specialty"], "specialty")
    _check(type(spec["kind"]) is str and spec["kind"] == "creature", "目前只接收普通兵种特长")
    _creature(spec["creature_id"], "specialty.creature_id")
    for key in _SPEC_FIELDS:
        _text(spec[key], "specialty."+key)
    _authorization(obj, obj["mode"] == "fixture")
    _fields(files, PORTRAITS, "头像文件")
    for key in PORTRAITS:
        _pcx(files[key], key)


def export(obj: dict, files: dict[str, bytes], slot: int, *, allow_fixture: bool = False) -> dict:
    """导出可序列化的整合草案。slot 必须来自外部预约，不能由作者在源文件指定。"""
    _int(slot, 247, 254, "slot")
    validate(obj, files, allow_fixture=allow_fixture)
    spec = obj["specialty"]
    skills = [(r["skill_id"], r["level"]) for r in obj["skills"]]
    skills += [(-1, 0)] * (2 - len(skills))
    troops = [(r["creature_id"], r["min"], r["max"]) for r in obj["army"]]
    troops += [(-1, 0, 0)] * (3 - len(troops))
    spell = obj["spell_id"]
    # HDAT 英雄记录，23 个有符号小端 i32。原始模板指针位一律为零。
    words = [obj["gender"], obj["race_id"], obj["class_id"], *skills[0], *skills[1],
             int(spell is not None), -1 if spell is None else spell,
             *(unit for unit, _, _ in troops), 0, 0, 0, 0, 0,
             *(value for row in troops for value in row[1:])]
    record = {
        "key": f"hero{slot}", "path": f"Heroes\\hero{slot}.str",
        "b_hex": struct.pack("<23i", *words).hex(),
        "s": ["", "", "", *(spec[k] for k in _SPEC_FIELDS), obj["name"], obj["biography"], ""],
        # i[0] 不能套用英雄号。由维护者复核头像索引与游戏加载器映射后指定。
        "i": [None, 1, spec["creature_id"], 0, 0, 0, 0, 0],
    }
    portraits = {src: {"path": f"Data/{prefix}{slot}.PCX", "width": w, "height": h,
                       "bytes": len(files[src]), "sha256": sha256(files[src]).hexdigest()}
                 for src, (prefix, w, h) in PORTRAITS.items()}
    canonical = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return {"schema": "hero.integration.v1", "mode": obj["mode"], "slot": slot,
            "requires_maintainer_review": True, "hero": deepcopy(obj),
            "hero_sha256": sha256(canonical.encode("utf-8")).hexdigest(),
            "record": record, "portraits": portraits}

