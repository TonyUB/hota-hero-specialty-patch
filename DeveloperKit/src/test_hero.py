"""只在内存中生成离线测试输入。不提供可上传的授权声明或游戏素材。"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import unittest

if __package__:
    from . import hero
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import hero


def _image(width, height):
    """生成无游戏素材的测试条纹，含 RLE 与 256 色调色板。"""
    header = bytearray(128)
    struct.pack_into("<4B4H", header, 0, 10, 5, 1, 8, 0, 0, width-1, height-1)
    struct.pack_into("<BHH", header, 65, 1, width, 1)
    pixels = b"".join(bytes((192 + width, y)) for y in range(height))
    return bytes(header) + pixels + b"\x0c" + bytes(range(256)) * 3


def fixture() -> tuple[dict, dict[str, bytes]]:
    """模拟字段，必须显式 allow_fixture=True 才能离线校验。绝不可上传。"""
    obj = hero.template()
    obj.update(mode="fixture", name="OFFTEST_N", biography="OFFTEST_B",
               gender=0, race_id=7, faction=0, class_id=1,
               skills=[{"skill_id": 0, "level": 2}],
               army=[{"creature_id": 0, "min": 1, "max": 3}])
    obj["specialty"].update(creature_id=0, name="OFFTEST_A", short="OFFTEST_S",
                            description="OFFTEST_D\n{OFFTEST_X}")
    obj["authorization"].update(event_id="OFFTEST_00001", statement="OFFLINE_TEST_ONLY",
                                hero_name="OFFTEST_N", name="OFFTEST_A", short="OFFTEST_S",
                                description="OFFTEST_D\n{OFFTEST_X}")
    return obj, {"portrait-small.pcx": _image(48, 32), "portrait-large.pcx": _image(58, 64)}


class TestHero(unittest.TestCase):
    def test_fresh_draft_is_unsigned(self):
        obj, images = fixture()
        draft = hero.template()
        self.assertFalse(any(draft["authorization"].values()))
        self.assertFalse(draft["specialty"]["name"])
        self.assertNotIn("slot", draft)
        draft["skills"].clear()
        self.assertEqual(len(hero.template()["skills"]), 1)
        with self.assertRaises(ValueError):
            hero.validate(draft, images)
        with self.assertRaises(ValueError):
            hero.validate(obj, images)
        with self.assertRaises(ValueError):
            hero.export(obj, images, 247)
        obj["mode"] = "submission"
        with self.assertRaises(ValueError):
            hero.validate(obj, images)
        with self.assertRaises(ValueError):
            hero.validate(obj, images, allow_fixture=True)

    def test_fixture_layout(self):
        obj, images = fixture()
        before = json.dumps(obj)
        self.assertIsNone(hero.validate(obj, images, allow_fixture=True))
        out = hero.export(obj, images, 247, allow_fixture=True)
        self.assertEqual(out, json.loads(json.dumps(out)))
        self.assertTrue(out["requires_maintainer_review"])
        self.assertEqual(out["mode"], "fixture")
        self.assertEqual(out["record"]["key"], "hero247")
        self.assertEqual(out["record"]["path"], r"Heroes\hero247.str")
        self.assertEqual(out["record"]["i"], [None, 1, 0, 0, 0, 0, 0, 0])
        self.assertEqual(out["record"]["s"][3:6],
                         [obj["specialty"][k] for k in ("name", "short", "description")])
        self.assertEqual(struct.unpack("<23i", bytes.fromhex(out["record"]["b_hex"])),
                         (0, 7, 1, 0, 2, -1, 0, 0, -1, 0, -1, -1,
                          0, 0, 0, 0, 0, 1, 3, 0, 0, 0, 0))
        for key, path in (("portrait-small.pcx", "Data/HCS247.PCX"),
                          ("portrait-large.pcx", "Data/HCL247.PCX")):
            self.assertEqual(out["portraits"][key]["path"], path)
            self.assertEqual(out["portraits"][key]["sha256"], sha256(images[key]).hexdigest())
        out["hero"]["army"].clear()
        self.assertEqual(before, json.dumps(obj))

    def test_full_layout(self):
        obj, images = fixture()
        obj["army"] += [{"creature_id": 0, "min": 1, "max": 1},
                        {"creature_id": 199, "min": 5, "max": 99}]
        obj["skills"].append({"skill_id": 29, "level": 3})
        obj["spell_id"] = 0
        out = hero.export(obj, images, 254, allow_fixture=True)
        words = struct.unpack("<23i", bytes.fromhex(out["record"]["b_hex"]))
        self.assertEqual(words[5:12], (29, 3, 1, 0, 0, 0, 199))
        self.assertEqual(words[17:], (1, 3, 1, 1, 5, 99))

    def test_closed_schema(self):
        for change in (
            lambda o: o.update(slot=248), lambda o: o.update(id=0),
            lambda o: o["specialty"].update(hero_id=250), lambda o: o.pop("authorization"),
            lambda o: o.update(schema="v2"), lambda o: o.update(faction=1),
            lambda o: o.update(class_id=24, faction=12), lambda o: o.update(gender=True),
            lambda o: o.update(race_id=-1), lambda o: o.update(spell_id=70),
            lambda o: o.update(spell_id=False), lambda o: o.update(skills=[]),
            lambda o: o["skills"].extend(o["skills"]), lambda o: o.update(army=[]),
            lambda o: o["skills"][0].update(level=0), lambda o: o["skills"][0].update(skill_id=30),
            lambda o: o["army"][0].update(min=4), lambda o: o["army"][0].update(max=100),
            lambda o: o["army"][0].update(min=1.0), lambda o: o["army"][0].update(creature_id=True),
            lambda o: o["army"].extend(o["army"]*3), lambda o: o["specialty"].update(kind="spell"),
            lambda o: o["authorization"].update(statement=""), lambda o: o["authorization"].update(event_id=""),
            lambda o: o["authorization"].update(hero_name="OFFTEST_Z"),
            lambda o: o["authorization"].update(name="OFFTEST_Z"),
            lambda o: o["authorization"].update(short="OFFTEST_Z"),
            lambda o: o["specialty"].update(description="OFFTEST_D\n{OFFTEST_Y}"),
            lambda o: o["specialty"].update(name="OFFTEST_Z"),
        ):
            obj, files = fixture()
            change(obj)
            with self.subTest(line=change.__code__.co_firstlineno), self.assertRaises(ValueError):
                hero.validate(obj, files, allow_fixture=True)

    def test_ranges(self):
        obj, files = fixture()
        for slot in (0, 246, 255, 1000, True, 247.0, "247", None):
            with self.subTest(slot=slot), self.assertRaises(ValueError):
                hero.export(obj, files, slot, allow_fixture=True)
        for cid in (-1, 122, 124, 126, 128, 145, 149, 150, 152, 200, 206, 208, 9999, False):
            obj["specialty"]["creature_id"] = cid
            with self.subTest(cid=cid), self.assertRaises(ValueError):
                hero.validate(obj, files, allow_fixture=True)

    def test_gbk_bytes_and_controls(self):
        obj, files = fixture()
        obj["name"] = obj["authorization"]["hero_name"] = "OFFTEST_测试"
        hero.validate(obj, files, allow_fixture=True)
        for text in ("OFFTEST_测试0", "OFFTEST_😀", "OFFTEST_\0", "OFFTEST_\r",
                     "OFFTEST_\tX", "OFFTEST_\nX", "OFFTEST_X "):
            obj["name"] = obj["authorization"]["hero_name"] = text
            with self.subTest(text=text), self.assertRaises(ValueError):
                hero.validate(obj, files, allow_fixture=True)
        obj, files = fixture()
        for text in ("OFFTEST_\r\nA", "OFFTEST_{", "OFFTEST_{{A}}", "OFFTEST_" + "字"*381):
            obj["specialty"]["description"] = obj["authorization"]["description"] = text
            with self.subTest(text=text), self.assertRaises(ValueError):
                hero.validate(obj, files, allow_fixture=True)

    def test_only_two_files(self):
        obj, files = fixture()
        for key in ("../portrait-small.pcx", r"X:\portrait-small.pcx", "Portrait-small.pcx",
                    "portrait-small.pcx:extra", "portrait-small.pcx/"):
            moved = files.copy()
            moved[key] = moved.pop("portrait-small.pcx")
            with self.subTest(key=key), self.assertRaises(ValueError):
                hero.validate(obj, moved, allow_fixture=True)
        for bad in ({}, {**files, "extra": b""}, {**files, "portrait-small.pcx": bytearray()}):
            with self.assertRaises(ValueError):
                hero.validate(obj, bad, allow_fixture=True)

    def test_bad_pcx(self):
        obj, files = fixture()
        src = files["portrait-small.pcx"]
        for bad in (b"", src[:128], files["portrait-large.pcx"], src[:-1], src + b"\0",
                    src[:128] + b"\xC0" + src[129:], src[:128] + b"\xff" + src[129:],
                    src[:-770] + src[-769:], src[:-769] + b"\x01" + src[-769:],
                    src[:-769] + b"\x00" + src[-768:]):
            with self.assertRaises(ValueError):
                hero.validate(obj, {**files, "portrait-small.pcx": bad}, allow_fixture=True)
        for offset in (0, 1, 2, 3, 4, 6, 8, 10, 65, 66):
            bad = bytearray(src)
            bad[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                hero.validate(obj, {**files, "portrait-small.pcx": bytes(bad)}, allow_fixture=True)


if __name__ == "__main__":
    unittest.main()

