# -*- coding: utf-8 -*-
"""教师教育网（qlteacher）适配端到端测试：本地模拟 yxjc + player 接口与播放页组件，用真实 Edge/Chrome + CDP 跑 QlteacherSite 完整流程。

模拟内容（接口结构按真实平台抓包还原）：
  GET  /api/lesson/lessons/my?projectId=...          我的课程（L1 未学、L2 已学完、学习中途新上线 L3）
  GET  /api/lesson/learning/url?projectId=&lessonId= →  player 学习地址
  GET  /api/learning/{token}/course                  章节与活动
  GET  /api/learning/{token}/activity/{aid}          活动详情（含视频弹题 examItems）
  PUT  /api/learning/{token}/duration/{kind}/{aid}/{actToken}/{seconds}  学习计时上报（-1 结算）
  POST /api/learning/{token}/test                    交卷（第一次故意不给 right 标记，靠返还的 rightAnswer 重提通过）
播放页组件：<video id="local_player"> 假播放器（时长/进度/暂停均按真实 video 属性暴露）+ 视频弹题 app-learning-video-question。

用法：python tests/e2e_qlteacher_test.py [--headed]
"""
import argparse
import asyncio
import json
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import core.paths as paths  # noqa: E402
from core.engine import LearningEngine  # noqa: E402
from core.rules import _merge, DEFAULT_RULES  # noqa: E402

LOCK = threading.Lock()

STATE = {
    "acts": {
        "v1": {
            "id": "v1", "title": "视频一：政策解读", "sessionType": "video", "status": 0, "mustLearn": 1,
            "learnMode": 2, "plus": False, "actToken": "tv1", "updateDurationInterval": 1,
            "ext": {"studyTime": 6, "duration": 0, "examItems": [
                {"id": "vq1", "typeName": "单选题", "workDuration": 2, "options": [
                    {"id": "vo1"}, {"id": "vo2", "right": True}]},
            ]},
        },
        "d1": {
            "id": "d1", "title": "图文一：学习材料", "sessionType": "teletext", "status": 0, "mustLearn": 1,
            "learnMode": 2, "plus": False, "actToken": "td1", "updateDurationInterval": 1,
            "ext": {"studyTime": 2, "duration": 0},
        },
        "e1": {
            "id": "e1", "title": "考试一：结业测试", "sessionType": "exam", "status": 0, "mustLearn": 1,
            "learnMode": 2, "plus": False, "actToken": "te1",
            "ext": {"examItems": [
                {"id": "eq1", "typeName": "单选题", "options": [{"id": "eo1"}, {"id": "eo2"}]},
                {"id": "eq2", "typeName": "多选题", "options": [{"id": "fo3"}, {"id": "fo4"}, {"id": "fo5"}]},
            ]},
        },
        "v3": {
            "id": "v3", "title": "视频三：新课视频", "sessionType": "video", "status": 0, "mustLearn": 1,
            "learnMode": 2, "plus": False, "actToken": "tv3", "updateDurationInterval": 1,
            "ext": {"studyTime": 3, "duration": 0},
        },
        "e2": {
            "id": "e2", "title": "考试二：页面测验（DOM 兜底）", "sessionType": "exam", "status": 0, "mustLearn": 1,
            "learnMode": 2, "plus": False, "actToken": "te2", "ext": {},
        },
        "e3": {
            "id": "e3", "title": "考试三：题库命中测试", "sessionType": "exam", "status": 0, "mustLearn": 1,
            "learnMode": 2, "plus": False, "actToken": "te3",
            "ext": {"examItems": [
                {"id": "bq1", "typeName": "单选题", "content": "我国教师继续教育的首要原则是什么？", "options": [
                    {"id": "bo1", "content": "按需施教、学以致用"}, {"id": "bo2", "content": "形式主义走过场"}]},
                {"id": "bq2", "typeName": "多选题", "content": "下列属于教师继续教育学习形式的有哪些？", "options": [
                    {"id": "bo3", "content": "集中培训"}, {"id": "bo4", "content": "网络研修"}, {"id": "bo5", "content": "校本研修"}]},
            ]},
        },
    },
    "accum": {"v1": 0, "d1": 0, "e1": 0, "v3": 0},
    "l1_done_at": 0.0,
    "test_submits": 0,
}

TOKEN_ACTS = {"tok1": ["v1", "d1", "e1"], "tok3": ["v3", "e2", "e3"]}
TOKEN_LESSON = {"tok1": "L1", "tok3": "L3"}
EXAM_KEYS = {
    "e1": {"eq1": ["eo2"], "eq2": ["fo3", "fo5"]},
    "e2": {"dq1": ["do2"], "dq2": ["dp2"]},
    "e3": {"bq1": ["bo2"], "bq2": ["bo3", "bo5"]},
}
EXAM_KEY = EXAM_KEYS["e1"]
LESSON_TOKEN = {"L1": "tok1", "L2": "tok2", "L3": "tok3"}


def _all_done(token):
    return all(STATE["acts"][a]["status"] == 1 for a in TOKEN_ACTS[token])


def _check_l1_done():
    if STATE["l1_done_at"] <= 0 and TOKEN_ACTS.get("tok1") and _all_done("tok1"):
        STATE["l1_done_at"] = time.time()


def _finished_map(token):
    return {a: 1 for a in TOKEN_ACTS[token] if STATE["acts"][a]["status"] == 1}


def _course_json(token):
    acts = [STATE["acts"][a] for a in TOKEN_ACTS[token]]
    return {"code": 200, "data": {
        "finished": _all_done(token),
        "sections": [{"id": "sec1", "title": "第一章", "courseSessions": acts}],
        "courseStat": {"finishedActs": _finished_map(token)},
        "lastLearnAct": None,
    }}


def _lessons_json():
    l1 = 1 if _all_done("tok1") else 0
    out = [
        {"id": "L1", "name": "2026专业课：课程一", "learnHour": 2, "allowLearn": True, "allowView": True,
         "lessonLearnStatus": {"status": l1}},
        {"id": "L2", "name": "2026专业课：课程二（已学完）", "learnHour": 1, "allowLearn": True, "allowView": True,
         "lessonLearnStatus": {"status": 1}},
    ]
    if l1 == 1 and STATE["l1_done_at"] and (time.time() - STATE["l1_done_at"]) >= 3.5:
        out.append({"id": "L3", "name": "2027新课：课程三（新上线）", "learnHour": 1, "allowLearn": True,
                    "allowView": True, "lessonLearnStatus": {"status": 1 if _all_done("tok3") else 0}})
    return {"code": 200, "msg": "ok", "data": {"list": out}}


def _page_shell(title):
    return ("<!doctype html><html><head><meta charset='utf-8'><title>%s</title></head>"
            "<body><h1>%s</h1></body></html>" % (title, title))


def _page_video(token, act):
    dur = int(act["ext"].get("studyTime") or 3)
    title = act["title"]
    return """<!doctype html><html><head><meta charset="utf-8"><title>%(title)s</title>
<style>#local_player{width:320px;height:180px;background:#000;display:block}</style></head>
<body>
<h3>%(title)s</h3>
<video id="local_player"></video>
<script>
(function(){
  const TOKEN = %(token)r, AID = %(aid)r, DUR = %(dur)d;
  const video = document.getElementById('local_player');
  let t = 0, playing = false, ended = false, rate = 1, muted = false, reported = 0;
  function def(name, getter, setter) {
    try { Object.defineProperty(video, name, {get: getter, set: setter, configurable: true}); }
    catch (e) { document.title = 'MOCK_ERR_' + name; }
  }
  def('duration', () => DUR);
  def('currentTime', () => t, (x) => { t = Number(x) || 0; });
  def('paused', () => !playing);
  def('ended', () => ended);
  def('muted', () => muted, (x) => { muted = !!x; });
  def('playbackRate', () => rate, (x) => { rate = Number(x) || 1; });
  video.play = () => { if (!ended) playing = true; return Promise.resolve(); };
  video.pause = () => { playing = false; };

  let QS = [], qOpen = false;
  const answered = {};
  fetch('/api/learning/' + TOKEN + '/activity/' + AID).then(r => r.json()).then(j => {
    const d = (j && j.data) || {};
    QS = ((d.activity || {}).ext || {}).examItems || [];
  }).catch(() => {});

  function putDuration(sec) {
    return fetch('/api/learning/' + TOKEN + '/duration/video/' + AID + '/' + %(act_token)r + '/' + sec,
                 {method: 'PUT'}).catch(() => {});
  }
  function openQuestion(key, items) {
    qOpen = true; playing = false;
    const root = document.createElement('app-learning-video-question');
    root.style.cssText = 'display:block;width:420px;min-height:90px;border:1px solid #888;padding:8px;';
    const ul = document.createElement('ul');
    items.forEach((it, qi) => {
      const li = document.createElement('li');
      const tt = document.createElement('div'); tt.textContent = '第' + (qi + 1) + '题：' + (it.content || '');
      li.appendChild(tt);
      const multi = /多选/.test(it.typeName || '');
      (it.options || []).forEach((o) => {
        const lab = document.createElement('label');
        lab.style.cssText = 'display:inline-block;margin-right:8px;';
        const inp = document.createElement('input');
        inp.type = multi ? 'checkbox' : 'radio';
        inp.name = 'q_' + qi;
        inp.dataset.oid = o.id; inp.dataset.qi = String(qi);
        lab.appendChild(inp);
        lab.appendChild(document.createTextNode(o.id));
        li.appendChild(lab);
      });
      ul.appendChild(li);
    });
    root.appendChild(ul);
    const btn = document.createElement('button'); btn.textContent = '提交';
    const msg = document.createElement('div'); msg.className = 'qmsg';
    btn.onclick = () => {
      const ok = items.every((it, qi) => {
        const sel = Array.from(root.querySelectorAll('input[data-qi="' + qi + '"]:checked'))
                         .map(x => x.dataset.oid).sort();
        const right = (it.options || []).filter(o => o.right).map(o => o.id).sort();
        return sel.length === right.length && sel.every((v, i) => v === right[i]);
      });
      if (ok) { if (root.parentNode) root.parentNode.removeChild(root); qOpen = false; answered[String(key)] = true; }
      else { msg.textContent = '你的题目没有答对，请重新作答！'; }
    };
    root.appendChild(btn);
    root.appendChild(msg);
    document.body.appendChild(root);
  }
  setInterval(() => {
    if (playing && !ended && !qOpen) {
      t = Math.min(DUR, t + 0.2 * rate);
      if (t >= DUR) { ended = true; playing = false; putDuration(-1); }
    }
    const whole = Math.floor(t);
    if (whole > reported) {
      const delta = whole - reported;
      reported = whole;
      putDuration(delta);
    }
    if (!qOpen && QS.length) {
      const q = QS.find(x => !answered[String(x.workDuration)] && t >= Number(x.workDuration));
      if (q) {
        const key = String(q.workDuration);
        openQuestion(key, QS.filter(x => String(x.workDuration) === key));
      }
    }
  }, 200);
})();
</script>
</body></html>""" % {"title": title, "token": token, "aid": act["id"], "dur": dur, "act_token": act["actToken"]}


def _page_timed(token, act):
    return """<!doctype html><html><head><meta charset="utf-8"><title>%(title)s</title></head>
<body><h3>%(title)s</h3><div id="article">图文内容占位</div>
<script>
(function(){
  const TOKEN = %(token)r, AID = %(aid)r, ACT_TOKEN = %(act_token)r;
  let stopped = false;
  function tick() {
    if (stopped) return;
    fetch('/api/learning/' + TOKEN + '/duration/txt/' + AID + '/' + ACT_TOKEN + '/1', {method: 'PUT'})
      .then(r => r.json())
      .then(j => {
        const st = j && j.data && j.data.actStatus;
        if (st === 1) { stopped = true; return; }
        setTimeout(tick, 800);
      })
      .catch(() => setTimeout(tick, 1200));
  }
  setTimeout(tick, 600);
})();
</script></body></html>""" % {"title": act["title"], "token": token, "aid": act["id"], "act_token": act["actToken"]}


def _page_exam_dom(token, act):
    """没有 examItems 的考试页：题目只存在于页面 DOM（app-learning-test），提交走页面自己的 /test 请求。"""
    return """<!doctype html><html><head><meta charset="utf-8"><title>%(title)s</title></head>
<body>
<h3>%(title)s</h3>
<app-learning-test style="display:block;width:640px;min-height:220px;padding:10px;border:1px solid #999;">
  <div class="q-item" style="margin-bottom:12px;">
    <div class="q-title" style="margin-bottom:6px;">1. 教育数字化对课堂教学的主要作用是？</div>
    <label style="display:block;"><input type="radio" name="dq1" data-oid="do1">A. 提升教学效率与质量</label>
    <label style="display:block;"><input type="radio" name="dq1" data-oid="do2">B. 取消教师讲课</label>
  </div>
  <div class="q-item" style="margin-bottom:12px;">
    <div class="q-title" style="margin-bottom:6px;">2. 下列属于教师专业发展途径的是？</div>
    <label style="display:block;"><input type="radio" name="dq2" data-oid="dp1">A. 不学习</label>
    <label style="display:block;"><input type="radio" name="dq2" data-oid="dp2">B. 校本研修与继续教育</label>
  </div>
  <button id="submitBtn">提交</button>
  <div id="result"></div>
</app-learning-test>
<script>
(function(){
  const TOKEN = %(token)r, AID = %(aid)r;
  const btn = document.getElementById('submitBtn');
  btn.onclick = () => {
    const items = Array.from(document.querySelectorAll('.q-item'));
    const answers = items.map(it => {
      const qid = it.querySelector("input[type='radio']").name;
      const sel = Array.from(it.querySelectorAll('input:checked')).map(x => x.dataset.oid).sort().join(',');
      return {questionId: qid, answer: sel};
    });
    fetch('/api/learning/' + TOKEN + '/test', {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({token: TOKEN, activityId: AID, answers: answers})})
      .then(r => r.json()).then(j => {
        const st = j && j.data && j.data.actStatus;
        document.getElementById('result').textContent = st === 1 ? '已提交通过' : '你的答案未通过，请重新作答';
        if (st !== 1) {
          if (!document.getElementById('retakeBtn')) {
            const rb = document.createElement('button');
            rb.id = 'retakeBtn'; rb.textContent = '重新答题';
            rb.onclick = () => {
              items.forEach(it => it.querySelectorAll('input').forEach(x => { x.checked = false; }));
              document.getElementById('result').textContent = '';
              rb.remove();
            };
            document.body.appendChild(rb);
          }
        } else { btn.disabled = true; }
      }).catch(() => {});
  };
})();
</script></body></html>""" % {"title": act["title"], "token": token, "aid": act["id"]}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    # ---------- 工具 ----------
    def _send(self, code, body=b"", ctype="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(body)
        except Exception:
            pass

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"))

    def _html(self, text):
        self._send(200, text.encode("utf-8"), "text/html; charset=utf-8")

    def _body_json(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(n) if n else b""
            return json.loads(raw.decode("utf-8")) if raw else {}
        except Exception:
            return {}

    # ---------- GET ----------
    def do_GET(self):
        u = urlparse(self.path)
        p = u.path
        q = parse_qs(u.query)
        with LOCK:
            if p == "/project/cz2026/lesson/learn":
                return self._html(_page_shell("我的课程"))
            if p == "/api/lesson/lessons/my":
                return self._json(_lessons_json())
            if p == "/api/lesson/learning/url":
                lid = (q.get("lessonId") or [""])[0]
                tok = LESSON_TOKEN.get(lid)
                host = self.headers.get("Host") or "127.0.0.1"
                if not tok:
                    return self._json({"code": 404, "msg": "课程不存在", "data": None})
                return self._json({"code": 200, "msg": "ok", "data": "http://%s/learning/%s" % (host, tok)})
            if p.startswith("/api/learning/"):
                parts = [x for x in p.split("/") if x]
                # api / learning / {token} / course|activity|...
                token = parts[2] if len(parts) > 2 else ""
                if token not in TOKEN_ACTS:
                    return self._json({"code": 404, "msg": "token 无效", "data": None})
                if len(parts) == 4 and parts[3] == "course":
                    return self._json(_course_json(token))
                if len(parts) == 5 and parts[3] == "activity":
                    aid = parts[4]
                    if aid not in TOKEN_ACTS[token]:
                        return self._json({"code": 404, "msg": "活动不存在", "data": None})
                    act = STATE["acts"][aid]
                    data = {
                        "activity": act,
                        "status": act["status"],
                        "actStatus": act["status"],
                        "actToken": act.get("actToken"),
                        "duration": STATE["accum"].get(aid, 0),
                        "examItems": (act.get("ext") or {}).get("examItems") or [],
                        "finishedActs": _finished_map(token),
                    }
                    return self._json({"code": 200, "msg": "ok", "data": data})
                return self._json({"code": 404, "msg": "未知接口", "data": None})
            if p.startswith("/learning/"):
                parts = [x for x in p.split("/") if x]
                # learning / {token} [/ {aid}]
                token = parts[1] if len(parts) > 1 else ""
                if token not in TOKEN_ACTS:
                    return self._html(_page_shell("无此课程"))
                if len(parts) == 2:
                    return self._html(_page_shell("player " + token))
                aid = parts[2]
                if aid not in TOKEN_ACTS[token]:
                    return self._html(_page_shell("无此活动"))
                act = STATE["acts"][aid]
                t = (act.get("sessionType") or "").lower()
                if t == "video":
                    return self._html(_page_video(token, act))
                if t in ("teletext", "doc", "link"):
                    return self._html(_page_timed(token, act))
                if t == "exam" and not ((act.get("ext") or {}).get("examItems")):
                    return self._html(_page_exam_dom(token, act))
                return self._html(_page_shell(act["title"]))
            if p == "/favicon.ico":
                return self._send(404, b"")
        return self._send(404, b"not found", "text/plain")

    # ---------- PUT ----------
    def do_PUT(self):
        u = urlparse(self.path)
        parts = [x for x in u.path.split("/") if x]
        # api / learning / {token} / duration / {kind} / {aid} / {actToken} / {seconds}
        if len(parts) == 8 and parts[0] == "api" and parts[1] == "learning" and parts[3] == "duration":
            token, kind, aid, act_token, sec_s = parts[2], parts[4], parts[5], parts[6], parts[7]
            try:
                sec = int(float(sec_s))
            except Exception:
                sec = 0
            with LOCK:
                if token not in TOKEN_ACTS or aid not in TOKEN_ACTS[token]:
                    return self._json({"code": 404, "msg": "参数错误", "data": None})
                act = STATE["acts"][aid]
                study = float((act.get("ext") or {}).get("studyTime") or 0)
                if sec < 0:
                    # 结算请求
                    if STATE["accum"].get(aid, 0) >= study:
                        act["status"] = 1
                    _check_l1_done()
                    return self._json({"code": 200, "msg": "ok", "data": {"actStatus": act["status"]}})
                if act["status"] != 1:
                    STATE["accum"][aid] = STATE["accum"].get(aid, 0) + sec
                    if STATE["accum"][aid] >= study:
                        act["status"] = 1
                _check_l1_done()
                return self._json({"code": 200, "msg": "ok", "data": {"actStatus": act["status"]}})
        return self._json({"code": 404, "msg": "not found", "data": None})

    # ---------- POST ----------
    def do_POST(self):
        u = urlparse(self.path)
        parts = [x for x in u.path.split("/") if x]
        # api / learning / {token} / test
        if len(parts) == 4 and parts[0] == "api" and parts[1] == "learning" and parts[3] == "test":
            token = parts[2]
            body = self._body_json()
            with LOCK:
                aid = str(body.get("activityId") or "")
                if token not in TOKEN_ACTS or aid not in TOKEN_ACTS[token]:
                    return self._json({"code": 404, "msg": "参数错误", "data": None})
                STATE["test_submits"] += 1
                ans = {}
                for a in (body.get("answers") or []):
                    qid = str(a.get("questionId") or "")
                    ans[qid] = sorted([x for x in str(a.get("answer") or "").split(",") if x])
                keys = EXAM_KEYS.get(aid, {})
                all_ok = bool(keys) and all(ans.get(qid) == sorted(rids) for qid, rids in keys.items())
                act = STATE["acts"][aid]
                if all_ok:
                    act["status"] = 1
                _check_l1_done()
                out_answers = {qid: {"rightAnswer": ",".join(rids)} for qid, rids in keys.items()}
                return self._json({"code": 200, "msg": "ok",
                                   "data": {"actStatus": 1 if all_ok else 0, "answers": out_answers}})
        return self._json({"code": 404, "msg": "not found", "data": None})


class QuietServer(ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        pass


async def run_test(headed: bool):
    tmp = Path(tempfile.mkdtemp(prefix="zx_ql_e2e_"))
    paths.data_dir = lambda: tmp  # type: ignore
    paths.progress_dir = lambda: (tmp / "progress")  # type: ignore
    paths.profile_dir = lambda: (tmp / "browser_profile")  # type: ignore
    (tmp / "progress").mkdir(parents=True, exist_ok=True)
    (tmp / "browser_profile").mkdir(parents=True, exist_ok=True)
    # 本地题库：用于验证「接口题目的题干/选项文字 → 题库匹配 → 首次交卷即通过」
    (tmp / "题库.json").write_text(json.dumps({"questions": [
        {"question": "我国教师继续教育的首要原则是什么？", "answer": "B"},
        {"question": "下列属于教师继续教育学习形式的有哪些？", "answer": ["A", "C"]},
        {"question": "与本次考试无关的干扰题", "answer": "A"},
    ]}, ensure_ascii=False), encoding="utf-8")

    server = QuietServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{port}/project/cz2026/lesson/learn"
    print(f"[test] mock qlteacher: {url}")
    print(f"[test] data dir: {tmp}")

    settings = {
        "course_url": url,
        "username": "",
        "password": "",
        "browser": "自动选择",
        "login_mode": "手动登录（推荐·最通用）",
        "playback_rate": 2.0,
        "mute": True,
        "auto_quiz": True,
        "fast_finish": False,
        "save_log": True,
        "quiz_source": "题库优先 + AI兜底",
        "bank_file": str(tmp / "题库.json"),
        "reading_dwell": 0.5,
        "watch_ratio": 0.95,
        "ql_monitor": True,
        "ql_monitor_interval": 2,
        "ql_exam_mode": "auto",
        "open_browser_headless": not headed,
    }
    rules = _merge(DEFAULT_RULES, {"qlteacher": {"url_keywords": ["127.0.0.1"]}})

    t0 = time.time()
    logs = []

    def on_log(level, msg):
        logs.append((level, msg))
        print(f"[{time.time()-t0:6.1f}s][{level}] {msg}", flush=True)
        if "进入自动监测" in msg and eng_ref["e"] is not None:
            try:
                if eng_ref["e"].store.counts().get("course", 0) >= 2:
                    eng_ref["e"].request_stop()
            except Exception:
                pass

    def on_status(s):
        print(f"[{time.time()-t0:6.1f}s][STATUS] {s}", flush=True)

    eng_ref = {"e": None}
    engine = LearningEngine(settings, rules=rules, on_log=on_log, on_status=on_status)
    eng_ref["e"] = engine

    timed_out = False
    try:
        await asyncio.wait_for(engine.run(), timeout=180)
    except asyncio.TimeoutError:
        timed_out = True
        engine.request_stop()
    finally:
        try:
            server.shutdown()
        except Exception:
            pass

    counts = engine.store.counts()
    all_text = "\n".join(m for _, m in logs)
    print("\n[test] counts:", counts)
    print("[test] status:", engine.store.data.get("status"))

    errors = []
    if timed_out:
        errors.append("运行超时（180s）")
    if engine.site is None or type(engine.site).__name__ != "QlteacherSite":
        errors.append(f"未识别为 QlteacherSite: {type(engine.site).__name__ if engine.site else None}")
    if counts.get("video") != 2:
        errors.append(f"视频完成数应为 2（v1 + 新课程 v3），实际 {counts.get('video')}")
    if counts.get("reading") != 1:
        errors.append(f"图文完成数应为 1，实际 {counts.get('reading')}")
    if counts.get("quiz") != 3:
        errors.append(f"考试完成数应为 3（e1 接口+rightAnswer 重提 / e2 DOM 兜底 / e3 题库命中），实际 {counts.get('quiz')}")
    if counts.get("course") != 2:
        errors.append(f"课程完成数应为 2（L1 + 新上线 L3），实际 {counts.get('course')}")
    checks = [
        ("视频弹题已自动作答并提交", "视频内嵌弹题未自动作答"),
        ("考试一：结业测试", "未处理考试活动"),
        ("第 2 次提交", "考试未按 rightAnswer 重提通过"),
        ("改为从页面识别题目（DOM 兜底）", "接口无题目时未走页面 DOM 兜底"),
        ("第 2 次，DOM 兜底", "DOM 兜底轮换猜未在第 2 次通过"),
        ("题库作答：我国教师继续教育的首要原则是什么？", "未用本地题库作答接口题目"),
        ("考试三：题库命中测试", "题库命中的考试未处理"),
        ("2027新课：课程三（新上线）", "未自动监测并学习新上线课程"),
        ("视频学习已达标", "视频未判定达标"),
        ("学习已达标", "图文/计时活动未判定达标"),
    ]
    for needle, desc in checks:
        if needle not in all_text:
            errors.append(f"{desc}（日志缺少「{needle}」）")
    # 已有保存的日志文件
    log_files = list((tmp / "logs").glob("学习日志_*.txt")) if (tmp / "logs").exists() else []
    if not log_files:
        errors.append("未生成 数据/logs/学习日志_*.txt")
    elif "进入自动监测" not in log_files[0].read_text(encoding="utf-8", errors="ignore"):
        errors.append("日志文件内容不完整")

    if errors:
        print("\n[test] FAILED:")
        for e in errors:
            print("  -", e)
        return 1
    print("\n[test] QLTEACHER E2E ALL PASSED ✅")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--headed", action="store_true", help="显示浏览器窗口（默认无头）")
    args = ap.parse_args()
    sys.exit(asyncio.run(run_test(args.headed)))
