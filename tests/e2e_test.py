# -*- coding: utf-8 -*-
"""端到端测试：本地模拟继续教育平台，用真实 Edge/Chrome + CDP 跑完整学习流程。

用法：python tests/e2e_test.py [--headed]
"""
import argparse
import asyncio
import json
import sys
import tempfile
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import core.paths as paths  # noqa: E402
from core.engine import LearningEngine  # noqa: E402
from core.rules import load_rules  # noqa: E402

EVENTS = []


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path.startswith("/api/event"):
            q = parse_qs(urlparse(self.path).query)
            EVENTS.append({k: v[0] for k, v in q.items()})
            body = b"ok"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--headed", action="store_true", help="显示浏览器窗口（默认无头）")
    args = ap.parse_args()

    tmp = Path(tempfile.mkdtemp(prefix="zx_e2e_"))
    # 隔离数据目录，避免污染真实配置
    paths.data_dir = lambda: tmp  # type: ignore
    paths.progress_dir = lambda: (tmp / "progress")  # type: ignore
    paths.profile_dir = lambda: (tmp / "browser_profile")  # type: ignore
    (tmp / "progress").mkdir(parents=True, exist_ok=True)
    (tmp / "browser_profile").mkdir(parents=True, exist_ok=True)

    # 题库
    bank = tmp / "题库.json"
    bank.write_text(json.dumps({
        "questions": [
            {"question": "继续教育的首要目标是提升教师的什么能力？", "answer": "A"},
            {"question": "下列属于继续教育学习形式的有哪些？", "answer": ["A", "B", "C"]},
        ]
    }, ensure_ascii=False), encoding="utf-8")

    # 本地模拟站点
    handler = partial(Handler, directory=str(ROOT / "tests"))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{port}/mock_site.html"
    print(f"[test] mock site: {url}")
    print(f"[test] data dir: {tmp}")

    settings = {
        "course_url": url,
        "username": "",
        "password": "",
        "browser": "自动选择",
        "playback_rate": 2.0,
        "mute": True,
        "auto_quiz": True,
        "quiz_source": "仅题库",
        "bank_file": str(bank),
        "reading_dwell": 0.35,
        "watch_ratio": 0.95,
        "open_browser_headless": not args.headed,
    }

    t0 = time.time()

    def on_log(level, msg):
        print(f"[{time.time()-t0:6.1f}s][{level}] {msg}", flush=True)

    def on_status(s):
        print(f"[{time.time()-t0:6.1f}s][STATUS] {s}", flush=True)

    engine = LearningEngine(settings, rules=load_rules(), on_log=on_log, on_status=on_status)
    try:
        await asyncio.wait_for(engine.run(), timeout=150)
    except asyncio.TimeoutError:
        engine.request_stop()
        print("[test] TIMEOUT")
        server.shutdown()
        sys.exit(2)

    server.shutdown()

    counts = engine.store.counts()
    ev_names = [e.get("event") for e in EVENTS]
    quiz_ev = [e for e in EVENTS if e.get("event") == "quiz_submit"]
    print("\n[test] events:", ev_names)
    print("[test] counts:", counts)
    print("[test] status:", engine.store.data.get("status"))

    errors = []
    if engine.store.data.get("status") != "completed":
        errors.append(f"最终状态不是 completed: {engine.store.data.get('status')}")
    if counts.get("video") != 2:
        errors.append(f"视频完成数应为 2，实际 {counts.get('video')}")
    if counts.get("quiz") != 1:
        errors.append(f"测验完成数应为 1，实际 {counts.get('quiz')}")
    if counts.get("reading") != 1:
        errors.append(f"阅读完成数应为 1，实际 {counts.get('reading')}")
    if counts.get("checkin") < 1:
        errors.append(f"签到完成数应 >=1，实际 {counts.get('checkin')}")
    if not quiz_ev:
        errors.append("未收到测验提交事件")
    elif quiz_ev[0].get("score") != "100":
        errors.append(f"测验得分应为 100，实际 {quiz_ev[0]}")
    if "all_done" not in ev_names:
        errors.append("未收到 all_done 事件")

    if errors:
        print("\n[test] FAILED:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print("\n[test] ALL PASSED ✅")


if __name__ == "__main__":
    asyncio.run(main())
