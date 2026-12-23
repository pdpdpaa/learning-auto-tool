# -*- coding: utf-8 -*-
"""元数据、进度归一化与学时认定逻辑单测（纯本地，不依赖浏览器）。

运行：  ../.venv/Scripts/python.exe -m unittest discover -s tests -p "test_progress.py" -v
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.smartedu import progress as P  # noqa: E402
from core.smartedu.meta import load_meta, ti_from, course_by_id  # noqa: E402


class MetaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta = load_meta()

    def test_modules_and_caps(self):
        m = self.meta
        self.assertEqual(len(m.modules), 5)
        caps = {x.title: x.cap for x in m.modules}
        self.assertEqual(caps["大力弘扬教育家精神"], 2.0)
        self.assertEqual(caps["数智素养提升"], 3.0)
        self.assertEqual(caps["科学素养提升"], 1.0)
        self.assertEqual(caps["心理健康教育能力提升"], 1.0)
        self.assertEqual(caps["学科教学能力提升"], 3.0)
        self.assertAlmostEqual(sum(caps.values()), 10.0)
        self.assertAlmostEqual(m.total_cap, 10.0)
        self.assertAlmostEqual(m.period_conversion_ratio, 2700.0)
        # 独立课程在前，阶段在后
        self.assertEqual([x.kind for x in m.modules], ["course", "course", "course", "course", "phase"])

    def test_resources(self):
        m = self.meta
        total = sum(len(x.resources) for x in m.modules)
        self.assertGreater(total, 800)
        phase = m.module([x.key for x in m.modules if x.kind == "phase"][0])
        self.assertEqual(len(phase.courses), 7)
        self.assertGreater(len(phase.resources), 200)
        # 每个资源的所属课程都在对应模块的课程列表里
        for mod in m.modules:
            cids = {c.id for c in mod.courses}
            for r in mod.resources:
                self.assertIn(r.course_id, cids)
                self.assertGreater(r.seconds, 0)
                self.assertTrue(r.resource_id)

    def test_ti_from(self):
        # 有 max_period(>=0) 直接用
        self.assertEqual(ti_from({"max_period": 2, "period": None}, 2700), 2.0)
        self.assertEqual(ti_from({"max_period": 0, "period": 99999}, 2700), 0.0)
        # 否则 floor(period / 2700 * 10) / 10
        self.assertEqual(ti_from({"max_period": -1, "period": 32728}, 2700), 12.1)
        self.assertEqual(ti_from({"max_period": None, "period": 31043}, 2700), 11.4)
        self.assertEqual(ti_from({"period": None}, 2700), 0.0)

    def test_phase_sub_course_ti(self):
        phase = self.meta.modules[-1]
        tis = {c.title: c.ti for c in phase.courses}
        self.assertEqual(tis["学校美育浸润行动"], 12.1)
        self.assertEqual(tis["学科美育教学改革专题培训"], 11.4)
        self.assertEqual(tis["有效开展每日综合体育活动"], 4.4)
        self.assertEqual(tis["跨学科实验设计"], 7.7)
        self.assertEqual(tis["孤独症教育骨干教师培训"], 25.4)
        self.assertEqual(tis["融合教育通识课程"], 28.3)
        self.assertEqual(tis["面向普教校长与教师的融合教育通识课实录"], 10.0)

    def test_course_by_id(self):
        c = course_by_id(self.meta, self.meta.modules[0].courses[0].id)
        self.assertIsNotNone(c)
        self.assertEqual(c.title, "大力弘扬教育家精神")
        self.assertIsNone(course_by_id(self.meta, "not-exist"))


class NormalizeTest(unittest.TestCase):
    def test_variants(self):
        cid = "c1"
        self.assertEqual(P.normalize_map({"data": {cid: 1.5}}), {cid: 1.5})
        self.assertEqual(P.normalize_map({cid: 2}), {cid: 2.0})
        self.assertEqual(P.normalize_map({"code": 0, "data": {"list": [{"course_id": cid, "period": "3.5"}]}}),
                         {cid: 3.5})
        self.assertEqual(P.normalize_map({"data": [{"courseId": cid, "learn_period": 0.25}]}), {cid: 0.25})
        self.assertEqual(P.normalize_map({"result": {cid: -1}}), {cid: 0.0})
        self.assertEqual(P.normalize_map([{"content_id": cid, "hours": 1}]), {cid: 1.0})

    def test_empty_means_zero(self):
        # 全新账号：接口返回空数据应归一化为空字典（已学习 0 学时），而不是解析失败
        self.assertEqual(P.normalize_map({}), {})
        self.assertEqual(P.normalize_map([]), {})
        self.assertEqual(P.normalize_map({"code": 0, "data": {}}), {})
        self.assertEqual(P.normalize_map({"code": 0, "data": []}), {})
        self.assertEqual(P.normalize_map({"code": 0, "data": None}), {})
        self.assertEqual(P.normalize_map({"data": {}}), {})
        self.assertEqual(P.normalize_map({"list": []}), {})
        # 响应码异常时不当作 0 学时
        self.assertIsNone(P.normalize_map({"code": 500, "data": {}}))
        self.assertIsNone(P.normalize_map({"code": 500, "data": None}))

    def test_invalid(self):
        self.assertIsNone(P.normalize_map(None))
        self.assertIsNone(P.normalize_map("oops"))
        self.assertIsNone(P.normalize_map({"code": 500, "msg": "err"}))
        self.assertIsNone(P.normalize_map([{"foo": "bar"}]))
        self.assertIsNone(P.normalize_map([1, 2, 3]))


class EvaluateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta = load_meta()
        cls.c = {}
        for m in cls.meta.modules:
            for c in m.courses:
                cls.c[c.title] = c.id

    def _screenshot_map(self):
        """用户 2026-12-22 截图中的进度：5 个模块均已认定满 10.00/10。"""
        c = self.c
        return {
            c["大力弘扬教育家精神"]: 3.15,
            c["数智素养提升"]: 6.28,
            c["科学素养提升"]: 3.08,
            c["心理健康教育能力提升"]: 2.15,
            # 阶段（学科教学能力提升）各子课程
            c["学校美育浸润行动"]: 1.39,
            c["学科美育教学改革专题培训"]: 1.08,
            c["有效开展每日综合体育活动"]: 0.0,
            c["跨学科实验设计"]: 0.0,
            c["孤独症教育骨干教师培训"]: 0.73,
        }

    def test_screenshot_scenario_all_complete(self):
        snap = P.snapshot(self.meta, self._screenshot_map())
        self.assertTrue(snap.complete)
        self.assertAlmostEqual(snap.overall_recognized, 10.0)
        self.assertAlmostEqual(snap.overall_cap, 10.0)
        got = {s.title: (round(s.recognized, 2), round(s.studied, 2)) for s in snap.states}
        self.assertEqual(got["大力弘扬教育家精神"], (2.0, 3.15))
        self.assertEqual(got["数智素养提升"], (3.0, 6.28))
        self.assertEqual(got["科学素养提升"], (1.0, 3.08))
        self.assertEqual(got["心理健康教育能力提升"], (1.0, 2.15))
        # 阶段：已学习 = 子课程之和；认定池 = Σ min(值, 子课程上限) = 3.20；认定 = min(3.20, 3.0)
        phase = [s for s in snap.states if s.kind == "phase"][0]
        self.assertAlmostEqual(phase.studied, 1.39 + 1.08 + 0.73, places=4)
        self.assertAlmostEqual(phase.raw_credit, 3.20, places=4)
        self.assertAlmostEqual(phase.recognized, 3.0, places=4)
        self.assertTrue(all(s.complete for s in snap.states))
        # 总体已学习 = 3.15 + 6.28 + 3.08 + 2.15 + 3.20 = 17.86（与截图一致）
        self.assertAlmostEqual(snap.overall_studied, 17.86, places=4)

    def test_fresh_account(self):
        snap = P.snapshot(self.meta, {})
        self.assertFalse(snap.complete)
        self.assertAlmostEqual(snap.overall_recognized, 0.0)
        self.assertTrue(all(s.recognized == 0.0 and s.studied == 0.0 for s in snap.states))

    def test_independent_course_capped(self):
        c = self.c
        snap = P.snapshot(self.meta, {c["科学素养提升"]: 5.0})
        s = [x for x in snap.states if x.title == "科学素养提升"][0]
        self.assertAlmostEqual(s.recognized, 1.0)
        self.assertAlmostEqual(s.studied, 5.0)
        self.assertTrue(s.complete)

    def test_phase_pool_and_cap(self):
        c = self.c
        # 子课程超上限只按上限计入认定池
        snap = P.snapshot(self.meta, {
            c["学校美育浸润行动"]: 1.2,
            c["学科美育教学改革专题培训"]: 0.5,
        })
        phase = [x for x in snap.states if x.kind == "phase"][0]
        self.assertAlmostEqual(phase.studied, 1.7)
        self.assertAlmostEqual(phase.raw_credit, 1.7)
        self.assertAlmostEqual(phase.recognized, 1.7)
        self.assertFalse(phase.complete)

        # 单个子课程学超多（15 > ti 12.1）：池只算 12.1，阶段认定截断到 3.0
        snap2 = P.snapshot(self.meta, {c["学校美育浸润行动"]: 15.0})
        phase2 = [x for x in snap2.states if x.kind == "phase"][0]
        self.assertAlmostEqual(phase2.studied, 15.0)
        self.assertAlmostEqual(phase2.raw_credit, 12.1)
        self.assertAlmostEqual(phase2.recognized, 3.0)
        self.assertTrue(phase2.complete)

    def test_complete_boundary(self):
        c = self.c
        snap = P.snapshot(self.meta, {c["科学素养提升"]: 0.996})
        s = [x for x in snap.states if x.title == "科学素养提升"][0]
        self.assertTrue(s.complete)       # >= cap - 0.005
        snap2 = P.snapshot(self.meta, {c["科学素养提升"]: 0.99})
        s2 = [x for x in snap2.states if x.title == "科学素养提升"][0]
        self.assertFalse(s2.complete)
        self.assertAlmostEqual(s2.ratio, 0.99)


if __name__ == "__main__":
    unittest.main(verbosity=2)
