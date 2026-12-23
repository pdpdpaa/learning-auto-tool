# -*- coding: utf-8 -*-
"""引擎离线模拟测试（无头 Edge/Chrome + 本地模拟平台，不需要真实账号）。

覆盖：
1. `_watch`：在模拟视频页上播放，验证“只播放需要的秒数后暂停”“1.0x 不触发反倍速”“被暂停后自动恢复”“播完返回 ended”；
2. `_dom_progress_map`：用模拟的培训主页卡片 DOM 验证学时文字解析；
3. `_study_url`：学习页 URL 参数；
4. `_read_progress`：通过本地 HTTP 模拟平台验证进度接口捕获；
5. `_study_loop`：快速引擎（跳过真实观看时长）+ 模拟平台，验证
   - 截图场景（已 10/10 学时）→ 直接判定完成、不打开任何视频；
   - 部分完成 → 只补未完成模块；
   - 全新账号 → 依次完成 5 个模块并返回 completed。

运行：  ../.venv/Scripts/python.exe -m unittest discover -s tests -p "test_engine_mock.py" -v
"""
import dataclasses
import json
import re
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.smartedu import progress as progress_mod  # noqa: E402
from core.smartedu import state as state_mod  # noqa: E402
from core.smartedu.engine import (PLAY_RATE, STATE_JS, StudyEngine,  # noqa: E402
                         fmt_sec)
from core.smartedu.meta import Resource, load_meta  # noqa: E402


# ============================================================
# 模拟视频页：用真实 <video> 元素 + 实例级属性覆写，模拟时间轴
# ============================================================
def video_html(duration: float, pause_at: float = -1.0, autostart: bool = False, ready: int = 4) -> str:
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>模拟学习页</title>
<style>#v{{width:640px;height:360px;background:#000;display:block}}</style></head><body>
<div>模拟学习页（视频时长 {duration} 秒）</div>
<video id="v" playsinline></video>
<script>
(function(){{
  const v = document.getElementById('v');
  const duration = {float(duration)};
  const pauseAt = {float(pause_at)};
  const st = {{ t: 0, paused: {str(not autostart).lower()}, ended: false, rate: 1, muted: false,
              seeking: false, ready: {int(ready)}, last: performance.now(), didAutoPause: false }};
  window.__playCalls = 0; window.__pauseCalls = 0; window.__speedPenalty = 0; window.__autoPaused = false;
  Object.defineProperty(v, 'duration', {{ get() {{ return duration; }} }});
  Object.defineProperty(v, 'currentTime', {{ get() {{ return st.t; }}, set(x) {{ st.t = x; }} }});
  Object.defineProperty(v, 'paused', {{ get() {{ return st.paused; }} }});
  Object.defineProperty(v, 'ended', {{ get() {{ return st.ended; }} }});
  Object.defineProperty(v, 'readyState', {{ get() {{ return st.ready; }} }});
  Object.defineProperty(v, 'seeking', {{ get() {{ return st.seeking; }} }});
  Object.defineProperty(v, 'muted', {{ get() {{ return st.muted; }}, set(x) {{ st.muted = !!x; }} }});
  Object.defineProperty(v, 'playbackRate', {{
    get() {{ return st.rate; }},
    set(x) {{
      st.rate = x;
      // 复现平台反倍速插件：检测到 >1.2x 立即暂停并重置为 1x
      if (x > 1.2) {{ st.paused = true; st.rate = 1; window.__speedPenalty += 1; }}
    }}
  }});
  v.play = function() {{
    if (st.ended) return Promise.resolve();
    st.paused = false; st.last = performance.now(); window.__playCalls += 1;
    return Promise.resolve();
  }};
  v.pause = function() {{ st.paused = true; window.__pauseCalls += 1; }};
  setInterval(function() {{
    const now = performance.now();
    const dt = (now - st.last) / 1000; st.last = now;
    if (!st.paused && !st.ended) {{
      st.t += dt * st.rate;
      if (pauseAt > 0 && !st.didAutoPause && st.t >= pauseAt) {{
        st.didAutoPause = true; st.paused = true; window.__autoPaused = true;
      }}
      if (st.t >= duration) {{ st.t = duration; st.ended = true; st.paused = true; }}
    }}
  }}, 40);
}})();
</script></body></html>"""


# ============================================================
# 模拟培训主页 + 进度接口
# ============================================================
TRAIN_HTML = """<!doctype html><html><head><meta charset="utf-8"><title>2026年暑期教师研修</title></head>
<body><h1>2026年“暑期教师研修”专题（基础教育）</h1>
<div id="app">加载中…</div>
<script>
setTimeout(function(){
  fetch('/users/u1/trains/t1/courses_period/actions/list')
    .then(function(r){ return r.json(); })
    .then(function(j){ document.getElementById('app').textContent = '已加载 ' + Object.keys(j.data || {}).length + ' 条'; });
}, 200);
</script></body></html>"""


class MockPlatform:
    """本地模拟平台：培训主页 + courses_period 进度接口（可累计 credit）。"""

    def __init__(self, initial=None):
        self.state = dict(initial or {})
        self.credit = {}
        self.lock = threading.Lock()
        self.requests = 0
        platform = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _send(self, code, ctype, body: bytes):
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                path = urlparse(self.path).path
                if path == "/training":
                    self._send(200, "text/html; charset=utf-8", TRAIN_HTML.encode("utf-8"))
                elif "courses_period/actions/list" in path:
                    with platform.lock:
                        platform.requests += 1
                        for cid, val in list(platform.credit.items()):
                            platform.state[cid] = round(platform.state.get(cid, 0.0) + val, 6)
                        platform.credit.clear()
                        data = dict(platform.state)
                    body = json.dumps({"code": 0, "data": data}, ensure_ascii=False).encode("utf-8")
                    self._send(200, "application/json; charset=utf-8", body)
                else:
                    self._send(404, "text/plain; charset=utf-8", b"not found")

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    @property
    def train_url(self) -> str:
        return f"http://127.0.0.1:{self.port}/training"

    def stop(self):
        try:
            self.httpd.shutdown()
            self.httpd.server_close()
        except Exception:
            pass


# ============================================================
# 快速引擎：保留真实的导航/进度捕获/选片/拼装逻辑，只把“看视频”变成瞬时记账
# ============================================================
class FastEngine(StudyEngine):
    def __init__(self, *args, platform: MockPlatform = None, dur_map=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.platform = platform
        self.dur_map = dur_map or {}
        self.watch_calls = []

    def _wait(self, sec: float) -> bool:
        if self.stop_event.is_set():
            return False
        time.sleep(min(0.01, max(0.0, sec)))
        return True

    def _wait_video_ready(self, page, timeout: float = 28.0) -> str:
        st = self._eval(page, STATE_JS) or {}
        if (st.get("flags") or {}).get("login"):
            return "login"
        if st.get("has") and float(st.get("d") or 0) > 1:
            return "ok"
        return "timeout"

    def _watch(self, page, target_advance: float, res: Resource) -> dict:
        st = self._eval(page, STATE_JS) or {}
        penalty = self._eval(page, "() => window.__speedPenalty || 0", default=0) or 0
        self._eval(page, "() => { const v = document.querySelector('video'); if (v) v.pause(); }", default=None)
        d = float(st.get("d") or 0)
        acc = max(0.0, min(float(target_advance), max(0.0, d - 0.1)))
        self.watch_calls.append({
            "res": res.resource_id, "course": res.course_id, "title": res.title,
            "target": float(target_advance), "advance": acc, "d": d, "penalty": penalty,
            "rate": st.get("rate"),
        })
        # 模拟平台按 2700 秒/学时把观看时长记入对应课程
        with self.platform.lock:
            self.platform.credit[res.course_id] = (
                self.platform.credit.get(res.course_id, 0.0) + acc / self.meta.period_conversion_ratio
            )
        return {"status": "done", "advance": acc, "last_t": acc}


# ============================================================
# 基类：启动无头浏览器
# ============================================================
class BrowserCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        cls._pw = sync_playwright().start()
        cls.browser = None
        errs = []
        for ch in ("msedge", "chrome", None):
            try:
                kw = dict(headless=True, args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
                if ch:
                    kw["channel"] = ch
                cls.browser = cls._pw.chromium.launch(**kw)
                break
            except Exception as e:
                errs.append(f"{ch}: {str(e)[:90]}")
        if cls.browser is None:
            try:
                cls._pw.stop()
            except Exception:
                pass
            raise unittest.SkipTest("无可用浏览器：" + " | ".join(errs))

    @classmethod
    def tearDownClass(cls):
        try:
            cls.browser.close()
        except Exception:
            pass
        try:
            cls._pw.stop()
        except Exception:
            pass


# ============================================================
# 1. _watch
# ============================================================
class WatchTest(BrowserCase):
    def setUp(self):
        self.meta = load_meta()
        self.page = self.browser.new_page()
        self.statuses = []
        self.eng = StudyEngine({"mute": True}, self.meta, on_status=self.statuses.append)
        self.eng._page = self.page
        self.eng._attach_page(self.page)

    def tearDown(self):
        try:
            self.page.close()
        except Exception:
            pass

    def _res(self, seconds):
        return Resource(resource_id="mock-res", title="模拟视频", seconds=int(seconds),
                        course_id=self.meta.modules[0].courses[0].id, order=0)

    def _open(self, duration, **kw):
        self.page.set_content(video_html(duration, **kw))
        self.page.wait_for_timeout(150)

    def test_done_after_target(self):
        self._open(10, autostart=False)
        t0 = time.time()
        wr = self.eng._watch(self.page, 2.5, self._res(10))
        el = time.time() - t0
        self.assertEqual(wr["status"], "done")
        self.assertGreaterEqual(wr["advance"], 2.5)
        self.assertLess(wr["advance"], 3.8)
        self.assertLess(el, 8.0)
        self.assertEqual(self.page.evaluate("() => window.__speedPenalty"), 0)
        self.assertEqual(self.page.evaluate("() => document.getElementById('v').playbackRate"), 1)
        self.assertTrue(self.page.evaluate("() => document.getElementById('v').paused"))
        self.assertGreaterEqual(self.page.evaluate("() => window.__playCalls"), 1)
        self.assertEqual(PLAY_RATE, 1.0)
        # 播放期间实时监测：状态回调里有“已看 X / 目标 Y”的刷新
        live = [s for s in self.statuses if s.startswith("播放中：") and "已看" in s and "目标" in s]
        self.assertTrue(live, self.statuses)
        self.assertIn("目标 2秒", live[-1])

    def test_resume_after_forced_pause(self):
        self._open(10, autostart=False, pause_at=1.0)
        t0 = time.time()
        wr = self.eng._watch(self.page, 2.5, self._res(10))
        el = time.time() - t0
        self.assertEqual(wr["status"], "done")
        self.assertTrue(self.page.evaluate("() => window.__autoPaused"))
        self.assertGreaterEqual(wr["advance"], 2.5)
        self.assertLess(wr["advance"], 4.5)
        self.assertGreaterEqual(self.page.evaluate("() => window.__playCalls"), 2)
        self.assertLess(el, 12.0)
        self.assertEqual(self.page.evaluate("() => window.__speedPenalty"), 0)

    def test_ended_before_target(self):
        self._open(2.0, autostart=False)
        t0 = time.time()
        wr = self.eng._watch(self.page, 10.0, self._res(2))
        el = time.time() - t0
        self.assertEqual(wr["status"], "ended")
        # 引擎在 t >= d-0.35 时即判结束，加上轮询间隔，advance 至少为 d-0.8
        self.assertGreaterEqual(wr["advance"], 1.2)
        self.assertLess(wr["advance"], 2.8)
        self.assertLess(el, 8.0)


# ============================================================
# 2. 学习页 URL / DOM 进度解析
# ============================================================
class MiscTest(BrowserCase):
    def setUp(self):
        self.meta = load_meta()
        self.page = self.browser.new_page()
        self.eng = StudyEngine({}, self.meta)
        self.eng._page = self.page
        self.eng._attach_page(self.page)

    def tearDown(self):
        try:
            self.page.close()
        except Exception:
            pass

    def test_study_url(self):
        c = self.meta.modules[0].courses[0]
        res = self.meta.modules[0].resources[0]
        url = self.eng._study_url(res, c)
        u = urlparse(url)
        self.assertEqual(u.scheme, "https")
        self.assertEqual(u.netloc, "basic.smartedu.cn")
        self.assertEqual(u.path, "/teacherTraining/courseDetail")
        q = parse_qs(u.query)
        self.assertEqual(q["courseId"], [c.id])
        self.assertEqual(q["tag"], [self.meta.train_title])
        self.assertIn("resourceId", q)
        # resource_id 在查询串中必须原样保留
        self.assertIn("resourceId=" + res.resource_id, url)

    def test_dom_progress_map(self):
        c = {x.title: x.id for m in self.meta.modules for x in m.courses}
        cards = [
            ("大力弘扬教育家精神", "3.15"),
            ("数智素养提升", "6.28"),
            ("科学素养提升", "3.08"),
            ("心理健康教育能力提升", "2.15"),
            ("学校美育浸润行动", "1.39"),
            ("学科美育教学改革专题培训", "1.08"),
            ("孤独症教育骨干教师培训", "0.73"),
        ]
        html = "<html><body>" + "".join(
            f'<div class="index-module_box_ab{i}"><div class="title">{t}</div>'
            f'<div class="desc">学习进度</div><div class="num">已学习 {v} 学时</div></div>'
            for i, (t, v) in enumerate(cards)
        ) + "</body></html>"
        self.page.set_content(html)
        got = self.eng._dom_progress_map(self.page)
        self.assertIsNotNone(got)
        self.assertAlmostEqual(got[c["大力弘扬教育家精神"]], 3.15)
        self.assertAlmostEqual(got[c["数智素养提升"]], 6.28)
        self.assertAlmostEqual(got[c["科学素养提升"]], 3.08)
        self.assertAlmostEqual(got[c["心理健康教育能力提升"]], 2.15)
        self.assertAlmostEqual(got[c["学校美育浸润行动"]], 1.39)
        self.assertAlmostEqual(got[c["学科美育教学改革专题培训"]], 1.08)
        self.assertAlmostEqual(got[c["孤独症教育骨干教师培训"]], 0.73)
        self.assertEqual(len(got), 7)


# ============================================================
# 3. 进度接口捕获 + 主循环
# ============================================================
class LoopTest(BrowserCase):
    def setUp(self):
        self.meta = load_meta()
        self.c = {x.title: x.id for m in self.meta.modules for x in m.courses}
        self.dur_map = {r.resource_id: r.seconds for m in self.meta.modules for r in m.resources}
        self.platforms = []
        self.pages = []
        # 本地断点记忆写入临时目录，测试不碰真实 数据/
        self._state_td = tempfile.TemporaryDirectory()
        self._state_patch = mock.patch.object(state_mod.paths, "data_dir", lambda: Path(self._state_td.name))
        self._state_patch.start()

    def tearDown(self):
        for p in self.pages:
            try:
                p.close()
            except Exception:
                pass
        for pf in self.platforms:
            pf.stop()
        try:
            self._state_patch.stop()
            self._state_td.cleanup()
        except Exception:
            pass

    def _make_page(self):
        page = self.browser.new_page()
        self.pages.append(page)

        def handler(route, request):
            qs = parse_qs(urlparse(request.url).query)
            rid = (qs.get("resourceId") or [""])[0]
            dur = self.dur_map.get(rid, 60)
            route.fulfill(status=200, content_type="text/html; charset=utf-8", body=video_html(dur))

        page.route(re.compile(r"^https://basic\.smartedu\.cn/teacherTraining/courseDetail.*"), handler)
        return page

    def _screenshot_map(self):
        c = self.c
        return {
            c["大力弘扬教育家精神"]: 3.15, c["数智素养提升"]: 6.28, c["科学素养提升"]: 3.08,
            c["心理健康教育能力提升"]: 2.15, c["学校美育浸润行动"]: 1.39,
            c["学科美育教学改革专题培训"]: 1.08, c["有效开展每日综合体育活动"]: 0.0,
            c["跨学科实验设计"]: 0.0, c["孤独症教育骨干教师培训"]: 0.73,
        }

    def _engine(self, platform, settings, train_url):
        meta = dataclasses.replace(self.meta, train_url=train_url)
        logs, snaps = [], []
        eng = FastEngine(settings, meta, platform=platform, dur_map=self.dur_map,
                         on_log=lambda lv, msg: logs.append((lv, msg)),
                         on_progress=lambda s: snaps.append(s))
        return eng, meta, logs, snaps

    def test_screenshot_scenario_already_complete(self):
        init = self._screenshot_map()
        platform = MockPlatform(init)
        self.platforms.append(platform)
        eng, _meta, logs, _snaps = self._engine(platform, {"buffer": 0.10}, platform.train_url)
        page = self._make_page()
        eng._page = page
        eng._attach_page(page)
        result = eng._study_loop()
        self.assertEqual(result, "completed")
        self.assertEqual(eng.watch_calls, [])
        self.assertTrue(any("无需再学习" in m for _lv, m in logs))
        snap = progress_mod.snapshot(self.meta, platform.state)
        self.assertTrue(snap.complete)
        self.assertAlmostEqual(snap.overall_recognized, 10.0)
        self.assertAlmostEqual(snap.overall_studied, 17.86, places=4)
        self.assertEqual(platform.requests, 1)

    def test_partial_account_only_fills_missing(self):
        c = self.c
        init = {
            c["大力弘扬教育家精神"]: 2.0,          # 已完成，不应再动
            c["数智素养提升"]: 2.5,                # 还差 0.5
            c["科学素养提升"]: 1.0,                # 已完成
        }
        platform = MockPlatform(init)
        self.platforms.append(platform)
        eng, _meta, logs, snaps = self._engine(platform, {"buffer": 0.0}, platform.train_url)
        page = self._make_page()
        eng._page = page
        eng._attach_page(page)
        result = eng._study_loop()
        self.assertEqual(result, "completed")
        snap = progress_mod.snapshot(self.meta, platform.state)
        self.assertTrue(snap.complete)
        # 已完成的课程学时未被改动
        self.assertAlmostEqual(platform.state[c["大力弘扬教育家精神"]], 2.0)
        self.assertAlmostEqual(platform.state[c["科学素养提升"]], 1.0)
        # 所有观看都发生在原本缺学时的模块里
        touched = {w["course"] for w in eng.watch_calls}
        self.assertNotIn(c["大力弘扬教育家精神"], touched)
        self.assertNotIn(c["科学素养提升"], touched)
        self.assertIn(c["数智素养提升"], touched)
        # 观看量合理：数智缺口 0.5 学时 ≈ 1350 秒（±3% 计划余量），不会多看到 3 学时
        watched = sum(w["advance"] for w in eng.watch_calls)
        self.assertGreaterEqual(watched, 1350)
        self.assertLess(watched, 2700 * (0.5 + 1.0 + 1.0 + 3.0) * 1.1)
        self.assertTrue(snaps and snaps[-1].complete)
        self.assertTrue(any("全部 10 学时已认定完成" in m for _lv, m in logs))

    def test_fresh_account_completes_all_modules(self):
        platform = MockPlatform({})
        self.platforms.append(platform)
        eng, _meta, logs, snaps = self._engine(platform, {"buffer": 0.0}, platform.train_url)
        page = self._make_page()
        eng._page = page
        eng._attach_page(page)
        t0 = time.time()
        result = eng._study_loop()
        el = time.time() - t0
        self.assertEqual(result, "completed")
        self.assertTrue(snaps and snaps[-1].complete)
        snap = progress_mod.snapshot(self.meta, platform.state)
        self.assertTrue(snap.complete)
        self.assertAlmostEqual(snap.overall_recognized, 10.0)
        self.assertGreaterEqual(len(eng.watch_calls), 5)
        # 全程 1.0x，从未触发反倍速
        self.assertTrue(all(w["penalty"] == 0 for w in eng.watch_calls))
        self.assertTrue(all(abs(float(w["rate"]) - 1.0) < 0.01 for w in eng.watch_calls))
        # 每个视频都只看了需要的那一段（绝不超过视频总长）
        self.assertTrue(all(w["advance"] <= w["d"] + 0.01 for w in eng.watch_calls))
        # 观看总量 ≈ 10 学时 × 2700 秒 × 1.03 计划余量，不会整门课全看完（全部资源 21.7 小时）
        total_watched = sum(w["advance"] for w in eng.watch_calls)
        self.assertGreaterEqual(total_watched, 10 * 2700)
        self.assertLess(total_watched, 10 * 2700 * 1.12)
        self.assertLess(total_watched, 0.5 * sum(self.dur_map.values()))
        self.assertTrue(any("全部 10 学时已认定完成" in m for _lv, m in logs), logs[-5:])
        self.assertLess(el, 120.0)

    def test_calibration_persisted_and_reused(self):
        """断点记忆：沿用上次校准节奏（1800 秒/学时）计算计划；实测后回写 2700 并保存进度快照。"""
        init = self._screenshot_map()
        init[self.c["数智素养提升"]] = 2.5          # 只有「数智」还差 0.5 学时
        platform = MockPlatform(init)
        self.platforms.append(platform)
        state_mod.save_calibration(self.meta.short_name, 1800.0)   # 上次校准结果
        eng, _meta, logs, snaps = self._engine(platform, {"buffer": 0.0}, platform.train_url)
        page = self._make_page()
        eng._page = page
        eng._attach_page(page)
        t0 = time.time()
        result = eng._study_loop()
        el = time.time() - t0
        self.assertEqual(result, "completed")
        self.assertTrue(any("沿用上次校准节奏" in m for _lv, m in logs), logs[:8])
        # 第一段：数智缺口 0.5 学时 × 1800 秒 × 1.03 = 927 秒（若没沿用记忆会是 0.5×2700×1.03≈1390.5）
        self.assertEqual(eng.watch_calls[0]["course"], self.c["数智素养提升"])
        self.assertAlmostEqual(eng.watch_calls[0]["target"], 927.0, delta=1.0)
        # 模拟平台实际按 2700 秒/学时入账 → 实测校准回写 2700 并持久化
        self.assertAlmostEqual(state_mod.load_calibration(self.meta.short_name), 2700.0, delta=0.5)
        saved = state_mod.load(self.meta.short_name)
        self.assertIsNotNone(saved)
        self.assertEqual(saved["short_name"], self.meta.short_name)
        self.assertEqual(len(saved["states"]), 5)
        self.assertAlmostEqual(saved["overall_recognized"], 10.0, places=3)
        self.assertEqual(saved["module_keys"], [m.key for m in self.meta.modules])
        self.assertTrue(snaps and snaps[-1].complete)
        self.assertLess(el, 90.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
