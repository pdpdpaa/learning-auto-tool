# -*- coding: utf-8 -*-
"""通用专题解析测试（换年/换网址不写死）：网址解析、Meta 组装、联网→缓存→离线兜底、配置持久化。

运行：  ../.venv/Scripts/python.exe -m unittest discover -s tests -p "test_discover.py" -v
"""
import copy
import json
import re
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
FIXTURES = Path(__file__).resolve().parent / "fixtures"

from core.smartedu import config, discover  # noqa: E402
from core.smartedu import progress as P  # noqa: E402
from core.smartedu.meta import load_meta, meta_from_dict  # noqa: E402


def _synth_2099():
    """合成的“2099 年”专题数据：1 门独立课程 + 1 个阶段（2 门子课程）+ 1 门停用课程 + 1 个非视频资源。"""
    info = {
        "train": {"id": "train-2099", "title": "2099年“暑期教师研修”专题（测试）",
                  "max_period": 4.0, "period_conversion_ratio": 2700},
        "train_phase_list": [
            {"id": "phase-1", "title": "阶段模块", "period_hour_limit": 2.0, "sort_number": 1},
        ],
        "train_course_ids": ["c-1", "c-2", "c-3"],
    }
    courses = [
        {"train_id": "train-2099", "course_id": "c-1", "status": 1, "title": "课程甲",
         "max_period": "2", "period": 9999, "phase_id": None, "sort_number": 5},
        {"train_id": "train-2099", "course_id": "c-2", "status": 1, "title": "子课程乙",
         "max_period": "-1", "period": 8100, "phase_id": "phase-1", "sort_number": 4},
        {"train_id": "train-2099", "course_id": "c-3", "status": 1, "title": "子课程丙",
         "max_period": "-1", "period": 5400, "phase_id": "phase-1", "sort_number": 3},
        {"train_id": "train-2099", "course_id": "c-off", "status": 0, "title": "停用课程",
         "max_period": "1", "period": 100, "phase_id": None, "sort_number": 2},
    ]

    def act(rid, title, secs, rtype="video"):
        return {
            "node_type": "activity", "node_name": title,
            "relations": {"activity": {"name": title, "activity_resources": [{
                "resource_id": rid, "resource_type": rtype, "study_time": secs,
                "video_extend": {"title": title, "files": [{"duration": secs + 100}]},
            }]}},
        }

    doc = {
        "node_type": "activity", "node_name": "文档",
        "relations": {"activity": {"name": "文档", "activity_resources": [{
            "resource_id": "r-doc", "resource_type": "document", "study_time": 100, "video_extend": None,
        }]}},
    }
    fulls = {
        "c-1": {"nodes": [{"node_type": "catalog", "node_name": "目录", "child_nodes": [
            act("r-1", "甲-1", 600), act("r-2", "甲-2", 300), doc,
        ]}]},
        "c-2": {"nodes": [act("r-3", "乙-1", 400)]},
        "c-3": {"nodes": [act("r-4", "丙-1", 500), act("r-5", "丙-2", 250)]},
    }
    return info, courses, fulls


def _fake_get_json_factory(info, courses, fulls, requested=None, short="2099jjsqpx"):
    def fake_get_json(suffix):
        if requested is not None:
            requested.append(suffix)
        if suffix == f"/teach/api_static/trains/{short}.json":
            return copy.deepcopy(info)
        if suffix == f"/teach/api_static/trains/{short}/train_courses.json":
            return copy.deepcopy(courses)
        m = re.match(r"^/teach/s_course/v2/business_courses/([^/]+)/course_relative_infos/zh-CN\.json$", suffix)
        if m:
            cid = m.group(1)
            if cid not in fulls:
                raise AssertionError("不应请求停用/不存在的课程：" + cid)
            return {"library_id": "lib-x", "course_detail": {"activity_set_id": "as-" + cid}}
        m = re.match(r"^/teach/s_course/v2/activity_sets/as-([^/]+)/fulls\.json$", suffix)
        if m:
            return copy.deepcopy(fulls[m.group(1)])
        raise AssertionError("未预期的请求：" + suffix)

    return fake_get_json


class ParseTrainUrlTest(unittest.TestCase):
    def test_common_forms(self):
        self.assertEqual(
            discover.parse_train_url("https://basic.smartedu.cn/training/2026jjsqpx"),
            ("https://basic.smartedu.cn/training/2026jjsqpx", "2026jjsqpx"))
        self.assertEqual(
            discover.parse_train_url("  https://basic.smartedu.cn/training/2027jjsqpx/  "),
            ("https://basic.smartedu.cn/training/2027jjsqpx", "2027jjsqpx"))
        self.assertEqual(
            discover.parse_train_url("https://basic.smartedu.cn/training/2026jjsqpx?from=share#top"),
            ("https://basic.smartedu.cn/training/2026jjsqpx", "2026jjsqpx"))
        self.assertEqual(
            discover.parse_train_url("basic.smartedu.cn/training/2028jjsqpx"),
            ("https://basic.smartedu.cn/training/2028jjsqpx", "2028jjsqpx"))
        # 其它域名/年份同样可用（不写死域名或年份）
        self.assertEqual(
            discover.parse_train_url("https://example.edu.cn/training/2030px?x=1"),
            ("https://example.edu.cn/training/2030px", "2030px"))

    def test_invalid(self):
        for bad in ("", "   ", "https://basic.smartedu.cn/",
                    "https://basic.smartedu.cn/teacherTraining/courseDetail?courseId=abc",
                    "not a url"):
            with self.assertRaises(discover.DiscoverError):
                discover.parse_train_url(bad)

    def test_pending_meta(self):
        m = discover.pending_meta("https://basic.smartedu.cn/training/2099jjsqpx")
        self.assertEqual(m.short_name, "2099jjsqpx")
        self.assertEqual(m.modules, [])
        m2 = discover.pending_meta("bad url")
        self.assertEqual(m2.short_name, "")
        self.assertEqual(m2.modules, [])


class BuildMetaDictTest(unittest.TestCase):
    def test_build_matches_bundled_seed(self):
        """用真实抓取过的平台静态数据重建，结果必须与内置种子逐条一致（共 5 模块 / 841 视频）。"""
        info = json.loads((FIXTURES / "2026jjsqpx.json").read_text(encoding="utf-8"))
        courses = json.loads((FIXTURES / "train_courses.json").read_text(encoding="utf-8"))
        seed = load_meta()
        rels = {}
        for c in courses:
            cid = c["course_id"]
            full = json.loads((FIXTURES / "data" / f"full_{cid}.json").read_text(encoding="utf-8"))
            rels[cid] = (seed.library_id, full)
        raw = discover.build_meta_dict(seed.train_url, seed.short_name, info, courses, rels)
        meta = meta_from_dict(raw)
        self.assertEqual(meta.train_id, seed.train_id)
        self.assertEqual(meta.train_title, seed.train_title)
        self.assertEqual(meta.short_name, seed.short_name)
        self.assertEqual(meta.library_id, seed.library_id)
        self.assertAlmostEqual(meta.total_cap, 10.0)
        self.assertAlmostEqual(meta.period_conversion_ratio, 2700.0)
        self.assertEqual(len(meta.modules), len(seed.modules))
        for a, b in zip(meta.modules, seed.modules):
            self.assertEqual((a.key, a.title, a.kind), (b.key, b.title, b.kind))
            self.assertAlmostEqual(a.cap, b.cap)
            self.assertEqual([c.id for c in a.courses], [c.id for c in b.courses])
            self.assertEqual([round(c.ti, 4) for c in a.courses], [round(c.ti, 4) for c in b.courses])
            self.assertEqual(
                [(r.resource_id, r.title, r.seconds, r.course_id, r.order, r.sub_title) for r in a.resources],
                [(r.resource_id, r.title, r.seconds, r.course_id, r.order, r.sub_title) for r in b.resources])

    def test_build_synthetic(self):
        info, courses, fulls = _synth_2099()
        rels = {cid: ("lib-x", fulls[cid]) for cid in fulls}
        raw = discover.build_meta_dict("https://basic.smartedu.cn/training/2099jjsqpx", "2099jjsqpx",
                                       info, courses, rels)
        meta = meta_from_dict(raw)
        self.assertEqual(meta.train_title, "2099年“暑期教师研修”专题（测试）")
        self.assertAlmostEqual(meta.total_cap, 4.0)
        self.assertEqual(meta.library_id, "lib-x")
        self.assertEqual([m.key for m in meta.modules], ["course:c-1", "phase:phase-1"])
        m1, ph = meta.modules
        self.assertEqual(m1.kind, "course")
        self.assertAlmostEqual(m1.cap, 2.0)
        self.assertEqual([r.resource_id for r in m1.resources], ["r-1", "r-2"])  # 文档资源被跳过
        self.assertEqual([r.order for r in m1.resources], [1, 2])
        self.assertEqual(m1.resources[0].sub_title, "")
        self.assertEqual(ph.kind, "phase")
        self.assertAlmostEqual(ph.cap, 2.0)
        self.assertEqual([c.id for c in ph.courses], ["c-2", "c-3"])
        self.assertEqual([round(c.ti, 2) for c in ph.courses], [3.0, 2.0])
        self.assertEqual([(r.resource_id, r.order, r.sub_title) for r in ph.resources], [
            ("r-3", 1, "子课程乙"), ("r-4", 1, "子课程丙"), ("r-5", 2, "子课程丙"),
        ])
        # 认定公式在新专题上同样成立
        snap = P.snapshot(meta, {"c-1": 1.5, "c-2": 0.5, "c-3": 0.25})
        self.assertEqual([round(s.recognized, 3) for s in snap.states], [1.5, 0.75])
        self.assertFalse(snap.complete)
        snap2 = P.snapshot(meta, {"c-1": 3.0, "c-2": 2.5})
        self.assertTrue(snap2.complete)

    def test_study_time_fallback_to_video_duration(self):
        info, courses, fulls = _synth_2099()
        # study_time 缺失时退化为 video_extend.files 里的 duration
        fulls["c-2"]["nodes"][0]["relations"]["activity"]["activity_resources"][0].pop("study_time")
        rels = {cid: ("lib-x", fulls[cid]) for cid in fulls}
        raw = discover.build_meta_dict("https://basic.smartedu.cn/training/2099jjsqpx", "2099jjsqpx",
                                       info, courses, rels)
        ph = [m for m in raw["modules"] if m["kind"] == "phase"][0]
        self.assertEqual(ph["resources"][0]["seconds"], 500)  # 400 + 100


class ResolveMetaTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cache = Path(self.tmp.name)
        self.info, self.courses, self.fulls = _synth_2099()
        self.url = "https://basic.smartedu.cn/training/2099jjsqpx"

    def tearDown(self):
        self.tmp.cleanup()

    def _patches(self, get_json, cache_dir=None):
        return (
            mock.patch.object(discover, "_get_json", side_effect=get_json),
            mock.patch.object(discover.paths, "cache_dir", lambda: (cache_dir or self.cache)),
        )

    def test_fetch_then_cache_then_offline(self):
        requested = []
        fake = _fake_get_json_factory(self.info, self.courses, self.fulls, requested)
        p1, p2 = self._patches(fake)
        with p1, p2:
            meta = discover.resolve_meta(self.url)
        self.assertEqual(meta.short_name, "2099jjsqpx")
        self.assertEqual(meta.train_url, self.url)
        self.assertEqual(meta.train_title, "2099年“暑期教师研修”专题（测试）")
        self.assertEqual([m.key for m in meta.modules], ["course:c-1", "phase:phase-1"])
        self.assertEqual(sum(len(m.resources) for m in meta.modules), 5)
        self.assertIn("/teach/api_static/trains/2099jjsqpx.json", requested)
        self.assertIn("/teach/api_static/trains/2099jjsqpx/train_courses.json", requested)
        self.assertNotIn("c-off", " ".join(requested))
        cache_file = self.cache / "meta_2099jjsqpx.json"
        self.assertTrue(cache_file.exists())
        saved = json.loads(cache_file.read_text(encoding="utf-8"))
        self.assertEqual(saved["short_name"], "2099jjsqpx")
        self.assertEqual(saved["library_id"], "lib-x")

        # 第二次：命中缓存，不联网
        p1, p2 = self._patches(AssertionError("命中缓存时不应联网"))
        with p1, p2:
            meta2 = discover.resolve_meta(self.url)
        self.assertEqual([m.key for m in meta2.modules], ["course:c-1", "phase:phase-1"])

        # 不联网的 load_cached_meta 也能取到
        p1, p2 = self._patches(AssertionError("不应联网"))
        with p1, p2:
            m3 = discover.load_cached_meta(self.url)
        self.assertIsNotNone(m3)
        self.assertEqual(m3.short_name, "2099jjsqpx")

    def test_stale_cache_refreshed_and_used_as_fallback(self):
        p1, p2 = self._patches(_fake_get_json_factory(self.info, self.courses, self.fulls))
        with p1, p2:
            discover.resolve_meta(self.url)
        cache_file = self.cache / "meta_2099jjsqpx.json"
        # 让缓存过期
        raw = json.loads(cache_file.read_text(encoding="utf-8"))
        raw["fetched_at"] = time.time() - discover.CACHE_TTL - 100
        cache_file.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")

        # 过期后：联网更新成功
        info2 = copy.deepcopy(self.info)
        info2["train"]["title"] = "2099年（更新后）"
        requested = []
        p1, p2 = self._patches(_fake_get_json_factory(info2, self.courses, self.fulls, requested))
        with p1, p2:
            meta = discover.resolve_meta(self.url)
        self.assertEqual(meta.train_title, "2099年（更新后）")
        self.assertTrue(requested)

        # 再次过期 + 网络失败：退回旧缓存并提示
        raw = json.loads(cache_file.read_text(encoding="utf-8"))
        raw["fetched_at"] = 0
        cache_file.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
        logs = []
        p1, p2 = self._patches(discover.DiscoverError("网络不可用"), )
        with p1, mock.patch.object(discover.paths, "cache_dir", lambda: self.cache):
            meta2 = discover.resolve_meta(self.url, log=lambda lv, m: logs.append((lv, m)))
        self.assertEqual(meta2.train_title, "2099年（更新后）")
        self.assertTrue(any(lv == "warn" for lv, _ in logs))

    def test_network_failure_without_cache_raises(self):
        p1, p2 = self._patches(discover.DiscoverError("请求平台数据失败：mock"))
        with p1, p2:
            with self.assertRaises(discover.DiscoverError):
                discover.resolve_meta("https://basic.smartedu.cn/training/2098jjsqpx", auto_switch=False)
        # 非预期异常也包装成 DiscoverError
        p1, p2 = self._patches(RuntimeError("boom"))
        with p1, p2:
            with self.assertRaises(discover.DiscoverError):
                discover.resolve_meta("https://basic.smartedu.cn/training/2098jjsqpx", auto_switch=False)

    def test_auto_switch_to_latest_when_old_url_dead(self):
        """旧网址失效（如往年专题已下线）：自动探测最新专题、切换并缓存，日志有记录。"""
        dead_short = "2098jjsqpx"
        alt_url = "https://basic.smartedu.cn/training/2099jjsqpx"

        def fake_get_json(suffix):
            if dead_short in suffix:
                raise discover.DiscoverError("请求平台数据失败：HTTP Error 403")
            return _fake_get_json_factory(self.info, self.courses, self.fulls)(suffix)

        logs = []
        with mock.patch.object(discover, "_get_json", side_effect=fake_get_json), \
             mock.patch.object(discover.paths, "cache_dir", lambda: self.cache), \
             mock.patch.object(discover, "find_latest_training",
                               return_value=(alt_url, "2099jjsqpx", copy.deepcopy(self.info))):
            meta = discover.resolve_meta("https://basic.smartedu.cn/training/2098jjsqpx",
                                         log=lambda lv, m: logs.append((lv, m)))
        self.assertEqual(meta.short_name, "2099jjsqpx")
        self.assertEqual(meta.train_url, alt_url)
        self.assertEqual(meta.train_title, "2099年“暑期教师研修”专题（测试）")
        self.assertEqual([m.key for m in meta.modules], ["course:c-1", "phase:phase-1"])
        self.assertTrue(any(lv == "warn" and "自动切换" in m for lv, m in logs), logs)
        self.assertTrue((self.cache / "meta_2099jjsqpx.json").exists())

        # 切换结果已缓存：后续直接命中，不再探测
        with mock.patch.object(discover, "_get_json", side_effect=AssertionError("命中缓存不应联网")), \
             mock.patch.object(discover.paths, "cache_dir", lambda: self.cache), \
             mock.patch.object(discover, "find_latest_training", side_effect=AssertionError("不应再探测")):
            meta2 = discover.resolve_meta(alt_url)
        self.assertEqual(meta2.short_name, "2099jjsqpx")

    def test_bad_url_raises(self):
        p1, p2 = self._patches(AssertionError("解析失败时不应联网"))
        with p1, p2:
            with self.assertRaises(discover.DiscoverError):
                discover.resolve_meta("https://basic.smartedu.cn/teacherTraining/courseDetail?courseId=x")

    def test_course_failure_isolated(self):
        """单门课程的相对信息/视频清单获取失败，不影响整个专题；记录 warn。"""
        base = _fake_get_json_factory(self.info, self.courses, self.fulls)

        def fake_get_json(suffix):
            if "business_courses/c-3/" in suffix:
                raise discover.DiscoverError("请求平台数据失败：HTTP Error 404")
            return base(suffix)

        logs = []
        with mock.patch.object(discover, "_get_json", side_effect=fake_get_json), \
             mock.patch.object(discover.paths, "cache_dir", lambda: self.cache):
            meta = discover.resolve_meta(self.url, log=lambda lv, m: logs.append((lv, m)))
        self.assertEqual([m.key for m in meta.modules], ["course:c-1", "phase:phase-1"])
        m1, ph = meta.modules
        self.assertEqual([r.resource_id for r in m1.resources], ["r-1", "r-2"])
        self.assertEqual([c.id for c in ph.courses], ["c-2", "c-3"])      # 课程仍在模块里
        self.assertEqual([r.resource_id for r in ph.resources], ["r-3"])  # c-3 的视频缺失但不影响 c-2
        self.assertTrue(any(lv == "warn" and "子课程丙" in m for lv, m in logs), logs)

    def test_all_course_resources_fail_raises(self):
        """所有课程都拿不到视频清单：视为获取失败（不缓存空清单）。"""
        def fake_get_json(suffix):
            if "course_relative_infos" in suffix or "fulls.json" in suffix:
                raise discover.DiscoverError("请求平台数据失败：HTTP Error 500")
            return _fake_get_json_factory(self.info, self.courses, self.fulls)(suffix)

        with mock.patch.object(discover, "_get_json", side_effect=fake_get_json), \
             mock.patch.object(discover.paths, "cache_dir", lambda: self.cache):
            with self.assertRaises(discover.DiscoverError) as ctx:
                discover.resolve_meta(self.url, auto_switch=False)
        self.assertIn("视频资源", str(ctx.exception))
        self.assertFalse((self.cache / "meta_2099jjsqpx.json").exists())

    def test_empty_active_courses_raises(self):
        courses = [dict(c, status=0) for c in self.courses]
        with mock.patch.object(discover, "_get_json",
                               side_effect=_fake_get_json_factory(self.info, courses, self.fulls)), \
             mock.patch.object(discover.paths, "cache_dir", lambda: self.cache):
            with self.assertRaises(discover.DiscoverError) as ctx:
                discover.resolve_meta(self.url, auto_switch=False)
        self.assertIn("课程列表为空", str(ctx.exception))

    def test_unknown_course_status_kept(self):
        courses = copy.deepcopy(self.courses)
        for c in courses:
            if c["course_id"] == "c-2":
                c["status"] = "2"
        active = discover._active_courses(self.info, courses)
        self.assertEqual([c["course_id"] for c in active], ["c-1", "c-2", "c-3"])
        self.assertNotIn("c-off", [c["course_id"] for c in active])

    def test_bundled_seed_used_offline_for_current_year(self):
        p1, p2 = self._patches(AssertionError("当年内置专题不应联网"))
        with p1, p2:
            meta = discover.resolve_meta("https://basic.smartedu.cn/training/2026jjsqpx")
            self.assertEqual(meta.short_name, "2026jjsqpx")
            self.assertEqual(len(meta.modules), 5)
            self.assertAlmostEqual(meta.total_cap, 10.0)
            cached = discover.load_cached_meta("https://basic.smartedu.cn/training/2026jjsqpx/")
            self.assertEqual(cached.short_name, "2026jjsqpx")
            self.assertIsNone(discover.load_cached_meta("https://basic.smartedu.cn/training/2098jjsqpx"))
            self.assertIsNone(discover.load_cached_meta("bad url"))


class LatestTrainingTest(unittest.TestCase):
    """按年度命名规律自动探测最新专题（不依赖写死的专题 ID/短名）。"""
    INFO = {"train": {"id": "train-x", "title": "2027年“暑期教师研修”专题（基础教育）", "max_period": 10.0}}

    def test_candidate_short_names(self):
        import datetime
        names = discover.candidate_short_names(datetime.date(2027, 7, 1))
        self.assertEqual(names[0], "2027jjsqpx")
        self.assertEqual(names, ["2027jjsqpx", "2026jjsqpx", "2028jjsqpx", "2025jjsqpx", "2029jjsqpx"])

    def test_probe_training(self):
        ok = json.dumps(self.INFO).encode("utf-8")
        with mock.patch.object(discover, "_http_get", return_value=ok) as m:
            got = discover.probe_training("2027jjsqpx")
        self.assertEqual(got["train"]["id"], "train-x")
        # 探测用单次请求（不重试）：retries=1
        self.assertEqual(m.call_args.kwargs.get("retries"), 1)
        with mock.patch.object(discover, "_http_get", side_effect=discover.DiscoverError("403")):
            self.assertIsNone(discover.probe_training("2098jjsqpx"))
        with mock.patch.object(discover, "_http_get", return_value=b"not json"):
            self.assertIsNone(discover.probe_training("2098jjsqpx"))
        with mock.patch.object(discover, "_http_get", return_value=b'{"train": null}'):
            self.assertIsNone(discover.probe_training("2098jjsqpx"))

    def test_find_latest_prefers_current_year(self):
        import datetime
        seen = []

        def fake_probe(short):
            seen.append(short)
            if short == "2027jjsqpx":
                return copy.deepcopy(self.INFO)
            raise AssertionError("找到当年专题后不应继续探测：" + short)

        with mock.patch.object(discover, "probe_training", side_effect=fake_probe):
            found = discover.find_latest_training(today=datetime.date(2027, 7, 1))
        self.assertEqual(found[0], "https://basic.smartedu.cn/training/2027jjsqpx")
        self.assertEqual(found[1], "2027jjsqpx")
        self.assertEqual(seen, ["2027jjsqpx"])

    def test_find_latest_falls_back_to_previous_year(self):
        import datetime

        def fake_probe(short):
            if short == "2026jjsqpx":
                info = copy.deepcopy(self.INFO)
                info["train"]["title"] = "2026年“暑期教师研修”专题（基础教育）"
                return info
            return None

        with mock.patch.object(discover, "probe_training", side_effect=fake_probe):
            found = discover.find_latest_training(today=datetime.date(2027, 1, 10))
        self.assertEqual(found[1], "2026jjsqpx")
        self.assertEqual(found[0], "https://basic.smartedu.cn/training/2026jjsqpx")

    def test_find_latest_none(self):
        import datetime
        logs = []
        with mock.patch.object(discover, "probe_training", return_value=None):
            found = discover.find_latest_training(log=lambda lv, m: logs.append((lv, m)),
                                                  today=datetime.date(2090, 1, 1))
        self.assertIsNone(found)
        self.assertTrue(any(lv == "warn" for lv, _ in logs))


class ConfigTrainUrlTest(unittest.TestCase):
    def test_default_and_persistence(self):
        self.assertEqual(config.DEFAULT_TRAIN_URL, "https://basic.smartedu.cn/training/2026jjsqpx")
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "config.json"
            with mock.patch.object(config, "config_path", lambda: p):
                d = config.load_settings()
                self.assertEqual(d["train_url"], config.DEFAULT_TRAIN_URL)
                self.assertEqual(set(d.keys()), {"browser", "buffer", "mute", "train_url"})
                d["train_url"] = "https://basic.smartedu.cn/training/2099jjsqpx"
                d["buffer"] = 0.05
                config.save_settings(d)
                d2 = config.load_settings()
                self.assertEqual(d2["train_url"], "https://basic.smartedu.cn/training/2099jjsqpx")
                self.assertAlmostEqual(d2["buffer"], 0.05)
                # 非法网址回退默认
                p.write_text(json.dumps({"train_url": "ftp://x", "buffer": 2}), encoding="utf-8")
                d3 = config.load_settings()
                self.assertEqual(d3["train_url"], config.DEFAULT_TRAIN_URL)
                self.assertAlmostEqual(d3["buffer"], 1.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
