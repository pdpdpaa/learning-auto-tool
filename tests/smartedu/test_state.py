# -*- coding: utf-8 -*-
"""本地断点记忆（core/state.py）单测：按专题分文件、快照/校准互不覆盖、模块结构校验。

运行：  ../.venv/Scripts/python.exe -m unittest discover -s tests -p "test_state.py" -v
"""
import dataclasses
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.smartedu import progress as P  # noqa: E402
from core.smartedu import state  # noqa: E402
from core.smartedu.meta import load_meta  # noqa: E402


class StateTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.patch = mock.patch.object(state.paths, "data_dir", lambda: Path(self.td.name))
        self.patch.start()
        self.meta = load_meta()
        c = {x.title: x.id for m in self.meta.modules for x in m.courses}
        self.snap = P.snapshot(self.meta, {c["大力弘扬教育家精神"]: 2.0, c["数智素养提升"]: 0.8})

    def tearDown(self):
        self.patch.stop()
        self.td.cleanup()

    def test_snapshot_roundtrip_and_file_location(self):
        payload = state.snapshot_payload(self.meta, self.snap, saved_at="12-22 23:50")
        state.save_snapshot(self.meta.short_name, payload)
        p = Path(self.td.name) / "进度" / "2026jjsqpx.json"
        self.assertTrue(p.exists())
        raw = state.load(self.meta.short_name)
        self.assertEqual(raw["short_name"], "2026jjsqpx")
        self.assertEqual(raw["saved_at"], "12-22 23:50")
        self.assertEqual(raw["module_keys"], [m.key for m in self.meta.modules])
        got = state.snapshot_from_state(raw, self.meta)
        self.assertIsNotNone(got)
        snap2, saved_at = got
        self.assertEqual(saved_at, "12-22 23:50")
        self.assertEqual([s.key for s in snap2.states], [s.key for s in self.snap.states])
        self.assertAlmostEqual(snap2.overall_recognized, 2.8, places=4)
        self.assertEqual([s.complete for s in snap2.states], [s.complete for s in self.snap.states])

    def test_per_topic_isolation(self):
        state.save_snapshot("2026jjsqpx", state.snapshot_payload(self.meta, self.snap))
        state.save_calibration("2026jjsqpx", 1500.0)
        # 另一个专题（新的一年）单独存，不覆盖旧年份
        meta_b = dataclasses.replace(self.meta, short_name="2099jjsqpx", train_title="2099测试")
        snap_b = P.snapshot(meta_b, {meta_b.modules[0].courses[0].id: 1.0})
        state.save_snapshot("2099jjsqpx", state.snapshot_payload(meta_b, snap_b))
        state.save_calibration("2099jjsqpx", 3300.0)

        prog_dir = Path(self.td.name) / "进度"
        self.assertTrue((prog_dir / "2026jjsqpx.json").exists())
        self.assertTrue((prog_dir / "2099jjsqpx.json").exists())
        self.assertAlmostEqual(state.load_calibration("2026jjsqpx"), 1500.0)
        self.assertAlmostEqual(state.load_calibration("2099jjsqpx"), 3300.0)
        raw_a = state.load("2026jjsqpx")
        self.assertAlmostEqual(raw_a["overall_recognized"], self.snap.overall_recognized, places=4)
        # 用 2099 的 meta 读 2026 的快照：短名/模块 key 不一致 → 不混用
        self.assertIsNone(state.snapshot_from_state(raw_a, meta_b))
        raw_b = state.load("2099jjsqpx")
        self.assertIsNone(state.snapshot_from_state(raw_b, self.meta))

    def test_snapshot_and_calibration_do_not_overwrite_each_other(self):
        state.save_snapshot(self.meta.short_name, state.snapshot_payload(self.meta, self.snap))
        state.save_calibration(self.meta.short_name, 1800.0, "标题")
        raw0 = state.load(self.meta.short_name)
        self.assertEqual(raw0["train_title"], "标题")
        state.save_snapshot(self.meta.short_name,
                            state.snapshot_payload(self.meta, self.snap, saved_at="12-22 23:55"))
        raw = state.load(self.meta.short_name)
        self.assertAlmostEqual(raw["sec_per_unit"], 1800.0)        # 写快照不丢校准
        self.assertEqual(raw["saved_at"], "12-22 23:55")
        self.assertEqual(raw["train_title"], self.meta.train_title)
        # 再写校准，快照不丢
        state.save_calibration(self.meta.short_name, 2100.0)
        raw2 = state.load(self.meta.short_name)
        self.assertAlmostEqual(raw2["sec_per_unit"], 2100.0)
        self.assertEqual(raw2["saved_at"], "12-22 23:55")
        self.assertAlmostEqual(raw2["overall_recognized"], self.snap.overall_recognized, places=4)

    def test_calibration_validation(self):
        self.assertEqual(state.load_calibration("不存在的专题"), 2700.0)
        state.save_calibration("2026jjsqpx", 100.0)          # 夹到下限
        self.assertEqual(state.load_calibration("2026jjsqpx"), 900.0)
        state.save_calibration("2026jjsqpx", 999999.0)       # 夹到上限
        self.assertEqual(state.load_calibration("2026jjsqpx"), 10800.0)
        state.save_calibration("2026jjsqpx", 2250.4)         # 保留 1 位小数
        self.assertEqual(state.load_calibration("2026jjsqpx"), 2250.4)
        state.save_calibration("2026jjsqpx", -1)             # 非法值忽略
        self.assertEqual(state.load_calibration("2026jjsqpx"), 2250.4)
        # 文件损坏 → 当作没记忆
        prog_dir = Path(self.td.name) / "进度"
        prog_dir.mkdir(parents=True, exist_ok=True)
        (prog_dir / "bad.json").write_text("{oops", encoding="utf-8")
        self.assertIsNone(state.load("bad"))
        self.assertEqual(state.load_calibration("bad"), 2700.0)

    def test_snapshot_structure_mismatch_rejected(self):
        raw = dict(state.snapshot_payload(self.meta, self.snap))
        raw["states"] = list(raw["states"])[:-1]   # 少一个模块（模拟某年模块变化）
        self.assertIsNone(state.snapshot_from_state(raw, self.meta))
        self.assertIsNone(state.snapshot_from_state({}, self.meta))
        self.assertIsNone(state.snapshot_from_state(None, self.meta))
        # 短名不符也不恢复
        raw2 = state.snapshot_payload(self.meta, self.snap)
        raw2["short_name"] = "2099jjsqpx"
        self.assertIsNone(state.snapshot_from_state(raw2, self.meta))


if __name__ == "__main__":
    unittest.main(verbosity=2)
