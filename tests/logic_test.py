# -*- coding: utf-8 -*-
"""核心逻辑单元测试（不启动浏览器）：题库映射、跳过课时不误报完成、倍速锁定后保持 1.0×。"""
import asyncio
import sys
import tempfile
import threading
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import core.paths as paths  # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix="zx_logic_"))
paths.data_dir = lambda: tmp  # type: ignore
paths.progress_dir = lambda: (tmp / "progress")  # type: ignore
paths.profile_dir = lambda: (tmp / "profile")  # type: ignore
(tmp / "progress").mkdir(parents=True, exist_ok=True)

from core.quiz import answer_to_indices  # noqa: E402
from core.progress import ProgressStore  # noqa: E402
from core.site_ylxue import YlxueSite, _norm_title  # noqa: E402


async def _ret(v):
    return v


class DummyEng:
    def __init__(self):
        self.stop_event = threading.Event()
        self.pause_event = threading.Event()
        self.settings = {"playback_rate": 2.0, "mute": True, "watch_ratio": 0.95}
        self.logs = []
        self.store = ProgressStore("http://x.test/")

    def log(self, lvl, msg):
        self.logs.append((lvl, msg))

    def _set_status(self, s):
        pass

    async def _reload_page(self):
        self.logs.append(("info", "__reload__"))

    async def _sleep(self, s):
        return True


def test_quiz_mapping():
    opts = [("A", "甲"), ("B", "乙"), ("C", "丙"), ("D", "丁")]
    assert answer_to_indices(1, opts) == [0]
    assert answer_to_indices(0, opts) == [0]
    assert answer_to_indices([2, 4], opts) == [1, 3]
    assert answer_to_indices("AC", opts) == [0, 2]
    assert answer_to_indices("乙", opts) == [1]
    print("quiz mapping ok")


async def test_step_play_skipped_lesson():
    eng = DummyEng()
    site = YlxueSite("http://www.wfgyxx.cn/")
    lessons = [
        {"idx": 0, "id": "l1", "finished": True, "active": False, "text": "第1节"},
        {"idx": 1, "id": "l2", "finished": False, "active": True, "text": "第2节"},
    ]
    site.skipped_lessons.add("l2")
    page = types.SimpleNamespace(url="http://www.wfgyxx.cn/studyCenter/play?tid=T1&cid=C1")
    went = []

    async def fake_frame(*a, **k):
        return object()

    async def fake_goto_my(eng_, page_, tid):
        went.append(("myCourse", tid))

    async def fake_goto_center(eng_, page_):
        went.append(("center",))

    site._frame_with_text = fake_frame
    site._close_notices = lambda *a, **k: _ret(None)
    site._wait_play_ready = lambda *a, **k: _ret(True)
    site._parse_lessons = lambda *a, **k: _ret(lessons)
    site._eval = lambda *a, **k: _ret("测试课程")
    site._goto_my_course = fake_goto_my
    site._goto_center = fake_goto_center
    site._reload_page = lambda *a, **k: _ret(None)

    res = await site.step_play(eng, page)
    assert res == "acted", res
    assert _norm_title("测试课程") in site.skipped_course_titles, "应记录跳过课程"
    assert not site.local_done_courses, "跳过课时时绝不能标记课程完成"
    assert not eng.store.data["done"]["course"], "不应写入课程完成记录"
    assert went and went[0] == ("myCourse", "T1"), went
    assert any("跳过该课程" in m for _, m in eng.logs), eng.logs
    print("step_play skipped-lesson ok")


async def test_step_my_course_with_skipped():
    eng = DummyEng()
    site = YlxueSite("http://www.wfgyxx.cn/")
    site.current_mycourse_title = "T1培训班"
    site.skipped_course_titles.add(_norm_title("测试课程"))
    page = types.SimpleNamespace(url="http://www.wfgyxx.cn/studyCenter/myCourse?tid=T1")
    went = []

    site._frame_with_text = lambda *a, **k: _ret(object())
    site._close_notices = lambda *a, **k: _ret(None)
    site._parse_courses = lambda *a, **k: _ret([
        {"idx": 0, "title": "测试课程", "pct": 0},
        {"idx": 1, "title": "课程B", "pct": 100},
    ])

    async def fake_goto_center(eng_, page_):
        went.append("center")

    site._goto_center = fake_goto_center
    res = await site.step_my_course(eng, page)
    assert res == "acted", res
    assert "T1培训班" in site.skipped_training_titles, "含跳过课程的培训班必须记为未完成"
    assert "T1培训班" not in site.completed_training_titles
    assert went == ["center"], went
    print("step_my_course skipped course ok")


async def test_step_my_course_all_done():
    eng = DummyEng()
    site = YlxueSite("http://www.wfgyxx.cn/")
    site.current_mycourse_title = "T2培训班"
    page = types.SimpleNamespace(url="http://www.wfgyxx.cn/studyCenter/myCourse?tid=T2")
    site._frame_with_text = lambda *a, **k: _ret(object())
    site._close_notices = lambda *a, **k: _ret(None)
    site._parse_courses = lambda *a, **k: _ret([
        {"idx": 0, "title": "课程A", "pct": 100},
        {"idx": 1, "title": "课程B", "pct": 100},
    ])
    site._goto_center = lambda *a, **k: _ret(None)
    res = await site.step_my_course(eng, page)
    assert res == "acted"
    assert "T2培训班" in site.completed_training_titles
    assert "T2" in site.tid_done
    print("step_my_course all-done ok")


async def test_step_center_skipped_training_not_complete():
    eng = DummyEng()
    site = YlxueSite("http://www.wfgyxx.cn/")
    site.skipped_training_titles.add("T1培训班")
    state = {"tab": ""}

    async def fake_click_tab(lc, tab_text):
        state["tab"] = tab_text
        return True

    async def fake_parse_center(lc):
        if state["tab"] == "专业课":
            return {"cards": [{"title": "T1培训班", "pct": 50, "hasView": True,
                               "hasSelect": False, "btns": ["查看课程"]}], "tabs": []}
        return {"cards": [{"title": "T2培训班", "pct": 100, "hasView": True,
                           "hasSelect": False, "btns": ["查看课程"]}], "tabs": []}

    site._click_tab = fake_click_tab
    site._parse_center = fake_parse_center
    site._close_notices = lambda *a, **k: _ret(None)
    site._frame_with_text = lambda *a, **k: _ret(object())
    page = types.SimpleNamespace(url="http://www.wfgyxx.cn/studyCenter")
    res = await site.step_center(eng, page)
    assert res == "waiting", f"存在被跳过的未完成培训班时不应返回 complete，实际 {res}"
    assert not any("学习任务已完成" in m for _, m in eng.logs), eng.logs
    print("step_center skipped-training ok")


async def test_rate_lock_keeps_1x():
    eng = DummyEng()
    site = YlxueSite("http://www.wfgyxx.cn/")
    lesson = {"idx": 0, "id": "l1", "finished": False, "active": True, "text": "第1节"}
    calls = {"t": 0, "ctrl": []}

    async def fake_start(eng_, page_, pf_, speed, mute):
        calls["ctrl"].append(("start", speed))

    async def fake_vctrl(pf_, op="play", speed=1.0, mute=True):
        calls["ctrl"].append((op, speed))

    async def fake_vstate(pf_):
        calls["t"] += 1
        t = calls["t"] * 2.0
        # 平台把倍速强制重置为 1.0
        return {"exists": True, "t": t, "d": 20.0, "paused": False, "ended": False, "rate": 1.0, "muted": True}

    async def fake_lessons(pf_):
        return [lesson]

    async def fake_wait_finished(*a, **k):
        return True

    site._start_video = fake_start
    site._vctrl = fake_vctrl
    site._vstate = fake_vstate
    site._parse_lessons = fake_lessons
    site._wait_lesson_finished = fake_wait_finished
    site._click_video_center = lambda *a, **k: _ret(False)
    res = await site._watch_video(eng, types.SimpleNamespace(), object(), lesson)
    assert res == "acted", res
    assert site.rate_locked, "应检测到平台锁倍速"
    assert calls["ctrl"][0] == ("start", 2.0)
    after = [s for op, s in calls["ctrl"][1:]]
    assert after and all(abs(s - 1.0) < 1e-6 for s in after), f"锁定后不得再设回 2×：{calls['ctrl']}"
    print("rate lock keeps 1.0x ok")


async def test_fast_mode_success_and_fallback():
    # _fast_finish：到末尾且网站标记完成 → True
    eng = DummyEng()
    eng.settings["fast_finish"] = True
    site = YlxueSite("http://www.wfgyxx.cn/")
    lesson = {"idx": 0, "id": "f1", "finished": False, "active": True, "text": "第1节"}
    calls = []

    async def state_at_end(pf_):
        return {"exists": True, "t": 99.6, "d": 100.0, "paused": False, "ended": True, "rate": 1.0}

    async def wait_yes(*a, **k):
        calls.append("wait")
        return True

    async def wait_no(*a, **k):
        calls.append("wait_no")
        return False

    site._vstate = state_at_end
    site._wait_lesson_finished = wait_yes
    assert await site._fast_finish(eng, object(), object(), lesson, timeout=3) is True
    assert calls == ["wait"], calls

    site2 = YlxueSite("http://www.wfgyxx.cn/")
    site2._vstate = state_at_end
    site2._wait_lesson_finished = wait_no
    assert await site2._fast_finish(eng, object(), object(), lesson, timeout=3) is False

    # step_play：首次极速失败 → 刷新回退；同一课时第二次不再尝试极速，走正常原速播放
    site3 = YlxueSite("http://www.wfgyxx.cn/")
    eng3 = DummyEng()
    eng3.settings["fast_finish"] = True
    counts = {"fast": 0, "watch": 0, "reload": 0}

    async def eng_reload():
        counts["reload"] += 1
        return True

    async def fake_fast(*a, **k):
        counts["fast"] += 1
        return False

    async def fake_watch(*a, **k):
        counts["watch"] += 1
        return "acted"

    site3._frame_with_text = lambda *a, **k: _ret(object())
    site3._close_notices = lambda *a, **k: _ret(None)
    site3._wait_play_ready = lambda *a, **k: _ret(True)
    site3._wait_video_ready = lambda *a, **k: _ret({"exists": True, "d": 100.0, "t": 0.0})
    site3._parse_lessons = lambda *a, **k: _ret([dict(lesson)])
    site3._eval = lambda *a, **k: _ret("测试课程")
    site3._fast_finish = fake_fast
    site3._watch_video = fake_watch
    eng3._reload_page = eng_reload
    page = types.SimpleNamespace(url="http://www.wfgyxx.cn/studyCenter/play?tid=T1&cid=C1")

    r1 = await site3.step_play(eng3, page)
    assert r1 == "acted" and counts == {"fast": 1, "watch": 0, "reload": 1}, counts
    r2 = await site3.step_play(eng3, page)
    assert r2 == "acted" and counts == {"fast": 1, "watch": 1, "reload": 1}, counts
    assert "f1" in site3.fast_tried and "f1" not in site3.local_done_courses

    # 极速成功：直接结束，不计入本地完成缓存、不调用原速播放
    site4 = YlxueSite("http://www.wfgyxx.cn/")
    eng4 = DummyEng()
    eng4.settings["fast_finish"] = True
    c4 = {"fast": 0, "watch": 0}

    async def fast_ok(*a, **k):
        c4["fast"] += 1
        return True

    async def watch_never(*a, **k):
        c4["watch"] += 1
        return "acted"

    site4._frame_with_text = lambda *a, **k: _ret(object())
    site4._close_notices = lambda *a, **k: _ret(None)
    site4._wait_play_ready = lambda *a, **k: _ret(True)
    site4._wait_video_ready = lambda *a, **k: _ret({"exists": True, "d": 100.0, "t": 0.0})
    site4._parse_lessons = lambda *a, **k: _ret([dict(lesson)])
    site4._eval = lambda *a, **k: _ret("测试课程")
    site4._fast_finish = fast_ok
    site4._watch_video = watch_never
    r4 = await site4.step_play(eng4, page)
    assert r4 == "acted" and c4 == {"fast": 1, "watch": 0}, c4

    # 关闭极速模式：直接原速播放
    site5 = YlxueSite("http://www.wfgyxx.cn/")
    eng5 = DummyEng()
    eng5.settings["fast_finish"] = False
    c5 = {"fast": 0, "watch": 0}

    async def fake_fast5(*a, **k):
        c5["fast"] += 1
        return True

    async def fake_watch5(*a, **k):
        c5["watch"] += 1
        return "acted"

    site5._frame_with_text = lambda *a, **k: _ret(object())
    site5._close_notices = lambda *a, **k: _ret(None)
    site5._wait_play_ready = lambda *a, **k: _ret(True)
    site5._wait_video_ready = lambda *a, **k: _ret({"exists": True, "d": 100.0, "t": 0.0})
    site5._parse_lessons = lambda *a, **k: _ret([dict(lesson)])
    site5._eval = lambda *a, **k: _ret("测试课程")
    site5._fast_finish = fake_fast5
    site5._watch_video = fake_watch5
    r5 = await site5.step_play(eng5, page)
    assert r5 == "acted" and c5 == {"fast": 0, "watch": 1}, c5
    print("fast mode success/fallback/off ok")


async def test_fast_finish_3s_tail():
    """极速模式：直接跳到视频结尾（offset=0），只跳一次即到 ended，不再反复回跳。"""
    eng = DummyEng()
    site = YlxueSite("http://www.wfgyxx.cn/")
    lesson = {"idx": 0, "id": "t1", "finished": False, "active": True, "text": "第1节"}
    eval_calls = []
    states = [
        {"exists": True, "t": 0.0, "d": 100.0, "paused": False, "ended": False},
        {"exists": True, "t": 100.0, "d": 100.0, "paused": True, "ended": True},
    ]
    idx = {"i": 0}

    async def fake_eval(pf_, script, arg=None, default=None):
        eval_calls.append((script, arg))
        return {"ok": True}

    async def fake_state(pf_):
        i = idx["i"]
        idx["i"] = min(i + 1, len(states) - 1)
        return dict(states[i])

    called = []

    async def wait_yes(*a, **k):
        called.append(k.get("timeout"))
        return True

    site._eval = fake_eval
    site._vstate = fake_state
    site._wait_lesson_finished = wait_yes
    site._click_video_center = lambda *a, **k: _ret(False)
    ok = await site._fast_finish(eng, object(), object(), lesson, timeout=8)
    assert ok is True
    assert len(eval_calls) == 1 and eval_calls[0][1]["offset"] == 0.0, eval_calls
    assert called and 4.0 <= called[0] <= 15.0, called
    print("fast finish direct-to-end ok")


async def test_fast_finish_clamped_tail():
    """实测平台会把落入最后 120 秒的跳转拉回到 时长-120s：识别为 tail，交给正常观看播完最后一段。"""
    eng = DummyEng()
    site = YlxueSite("http://www.wfgyxx.cn/")
    lesson = {"idx": 0, "id": "c1", "finished": False, "active": True, "text": "第1节"}
    states = [
        {"exists": True, "t": 1.4, "d": 2167.44, "paused": False, "ended": False},
        {"exists": True, "t": 2047.44, "d": 2167.44, "paused": False, "ended": False},
    ]
    idx = {"i": 0}

    async def fake_state(pf_):
        i = idx["i"]
        idx["i"] = min(i + 1, len(states) - 1)
        return dict(states[i])

    seeks = []

    async def fake_eval(pf_, script, arg=None, default=None):
        seeks.append(arg)
        return {"ok": True}

    site._vstate = fake_state
    site._eval = fake_eval
    site._click_video_center = lambda *a, **k: _ret(False)
    r = await site._fast_finish(eng, object(), object(), lesson, timeout=6)
    assert r == "tail", r
    assert len(seeks) == 1 and seeks[0]["offset"] == 0.0, seeks
    assert any("限制在末尾前约" in m for _, m in eng.logs), eng.logs

    # step_play 收到 "tail"：直接接着正常播完最后一段（不刷新、不当作失败）
    site2 = YlxueSite("http://www.wfgyxx.cn/")
    eng2 = DummyEng()
    eng2.settings["fast_finish"] = True
    cnt = {"watch": 0, "reload": 0}

    async def fake_fast_tail(*a, **k):
        return "tail"

    async def fake_watch(*a, **k):
        cnt["watch"] += 1
        return "acted"

    async def fake_reload():
        cnt["reload"] += 1

    site2._frame_with_text = lambda *a, **k: _ret(object())
    site2._close_notices = lambda *a, **k: _ret(None)
    site2._wait_play_ready = lambda *a, **k: _ret(True)
    site2._wait_video_ready = lambda *a, **k: _ret({"exists": True, "d": 100.0, "t": 0.0})
    site2._parse_lessons = lambda *a, **k: _ret([dict(lesson)])
    site2._eval = lambda *a, **k: _ret("测试课程")
    site2._fast_finish = fake_fast_tail
    site2._watch_video = fake_watch
    eng2._reload_page = fake_reload
    page = types.SimpleNamespace(url="http://www.wfgyxx.cn/studyCenter/play?tid=T1&cid=C1")
    r2 = await site2.step_play(eng2, page)
    assert r2 == "acted" and cnt == {"watch": 1, "reload": 0}, cnt
    print("fast finish clamped-tail ok")


def test_alook_js_patch():
    from core.site_ylxue import _patch_myplayer_js, _ALOOK_GUARD_SNIPPET
    src = "foo();" + _ALOOK_GUARD_SNIPPET + "bar()}else;baz();"
    out, ok = _patch_myplayer_js(src)
    assert ok and "if(false){" in out and _ALOOK_GUARD_SNIPPET not in out
    assert "bar()}else;baz();" in out
    out2, ok2 = _patch_myplayer_js("var x = 1;")
    assert (not ok2) and out2 == "var x = 1;"
    print("alook js patch ok")


def test_runlog_and_generic_cfg():
    from core.runlog import RunLog
    from core.rules import _merge, DEFAULT_RULES
    from core.site_ylxue import detect_ylxue

    d = tmp / "logs_test"
    rl = RunLog(d, keep=2)
    rl.write("info", "第一行\n第二行")
    rl.write("error", "boom")
    rl.close()
    assert rl.path and rl.path.exists()
    txt = rl.path.read_text(encoding="utf-8")
    assert "[INFO] 第一行" in txt and "[INFO] 第二行" in txt and "[ERROR] boom" in txt

    # 规则覆盖：不写死培训班 tab 和按钮文案
    rules = _merge(DEFAULT_RULES, {"ylxue": {"center_tabs": ["选修课", "公需课"],
                                             "view_texts": ["进入学习"], "url_keywords": ["jxjy.example"]}})
    site = YlxueSite("https://jxjy.example.edu.cn/", rules)
    assert site.base == "https://jxjy.example.edu.cn"
    assert site.cfg["center_tabs"] == ["选修课", "公需课"] and site.cfg["view_texts"] == ["进入学习"]
    assert YlxueSite("http://www.wfgyxx.cn/").cfg["center_tabs"] == ["专业课", "公需课"]
    # 年份标签 + 培训班类型标签的规划：年份只取当前年，类型保留并兜底
    y, tabs_ = site._plan_center_tabs(["全部", "2026", "2025", "专业课", "公需课"], cur_year=2026)
    assert y == "2026" and tabs_ == ["专业课", "公需课", "选修课"], (y, tabs_)
    y2, tabs2 = site._plan_center_tabs(["2025", "2024", "专业课"], cur_year=2026)
    assert y2 == "2025" and tabs2 == ["专业课", "选修课", "公需课"], (y2, tabs2)  # 配置兜底补齐
    y3, tabs3 = site._plan_center_tabs([], cur_year=2026)
    assert y3 is None and tabs3 == ["选修课", "公需课"], (y3, tabs3)
    y4, tabs4 = site._plan_center_tabs(["全部", "2026年", "公需课", "选修课"], cur_year=2026)
    assert y4 == "2026年" and tabs4 == ["公需课", "选修课"], (y4, tabs4)

    # 平台识别：插件 iframe 特征（任意域名）/ 配置关键字
    class _F:
        url = "https://plugservice-v3.ylxue.net/learning/center"

    class _P:
        frames = [_F()]
        url = "https://some-other-region.example.cn/study"

    assert detect_ylxue(_P()) is True

    class _F2:
        url = "https://plugservice-v3.ylxue.net/learning/center"

    class _P2:
        frames = []
        url = "https://jxjy.example.edu.cn/"

    assert detect_ylxue(_P2(), rules) is True
    assert detect_ylxue(_P2()) is False
    print("runlog & generic cfg ok")


def test_qlteacher_logic():
    """教师教育网（qlteacher）适配的纯逻辑：接口数据结构解析、必学/完成判定、弹题与试卷作答、规则覆盖、平台识别。"""
    from core.site_qlteacher import (
        parse_project_id, parse_learning_url, collect_lessons, lesson_status, lesson_done,
        lesson_need_learn, flatten_activities, act_need_learn, activity_finished, activity_type,
        activity_ext, exam_questions, video_question_groups, pick_question_key,
        build_video_question_answers, build_test_answers, parse_test_result,
        detect_qlteacher, QlteacherSite, fmt_duration, normalize_question,
        option_id, option_text, solve_question_indices,
        DOM_EXAM_JS, DOM_ANSWER_EXAM_JS, CONFIRM_EXAM_JS, DOM_RETAKE_JS,
    )
    from core.rules import _merge, DEFAULT_RULES
    from core.engine import LearningEngine

    # 1) 项目编号：每年/每活动网址变化都从网址里解析，不写死
    assert parse_project_id("https://yxjc.qlteacher.com/project/cz2026/lesson/learn") == "cz2026"
    assert parse_project_id("https://yxjc.qlteacher.com/pre-project/2027cx/lesson/learn?x=1#/a") == "2027cx"
    assert parse_project_id("https://yxjc.qlteacher.com/project/cz2026") == "cz2026"
    assert parse_project_id("https://yxjc.qlteacher.com/lesson/learn?projectId=2028cx") == "2028cx"
    assert parse_project_id("https://yxjc.qlteacher.com/lesson/learn?project_id=PY2029") == "PY2029"
    assert parse_project_id("https://yxjc.qlteacher.com/") == ""

    # 2) 学习地址解析
    o, t, p = parse_learning_url("https://player.qlteacher.com/learning/tok123/act9")
    assert (o, t, p) == ("https://player.qlteacher.com", "tok123", "/learning/tok123/act9")
    assert parse_learning_url("https://player.qlteacher.com/learning")[1] == ""
    assert parse_learning_url("")[1] == ""
    assert fmt_duration(0) == "0:00" and fmt_duration(3600) == "1:00:00" and fmt_duration(125) == "2:05"

    # 3) 课程列表递归收集（多层分组、按 id 去重、无 lessonLearnStatus 的字段兜底）
    payload = {"code": 200, "data": {"groups": [
        {"name": "G1", "lessons": [
            {"id": "L1", "name": "课程一", "lessonLearnStatus": {"status": 1}, "allowLearn": True},
            {"id": "L2", "name": "课程二", "lessonLearnStatus": {"status": -1}},
        ]},
        {"name": "G2", "lessons": [
            {"id": "L2", "name": "课程二(重复)", "lessonLearnStatus": {"status": -1}},
            {"id": "L3", "name": "课程三", "learnHour": 2},
        ]},
        {"name": "G3", "lessons": [
            {"id": "L4", "name": "课程四", "lessonStatus": 2},
            {"id": "L5", "name": "课程五", "lessonLearnStatus": {"status": 0}, "allowLearn": False},
            {"id": "L6", "name": "课程六", "lessonLearnStatus": {"status": 0}, "allowView": False},
        ]},
        {"id": "GX", "name": "分组本身不是课程"},
    ]}}
    ls = collect_lessons(payload)
    assert sorted(x["id"] for x in ls) == ["L1", "L2", "L3", "L4", "L5", "L6"], [x["id"] for x in ls]
    by = {x["id"]: x for x in ls}
    assert lesson_status(by["L1"]) == 1 and lesson_status(by["L2"]) == -1 and lesson_status(by["L4"]) == 2
    assert lesson_status(by["L3"]) == -1, "无状态字段的课程按未学习处理"
    assert lesson_done(by["L1"]) and lesson_done(by["L4"]) and not lesson_done(by["L2"])
    assert lesson_done(by["L4"], [1]) is False, "finished_statuses 可配置：只认 1 时超时完成不算"
    assert lesson_need_learn(by["L2"]) and lesson_need_learn(by["L3"])
    assert not lesson_need_learn(by["L1"])
    assert not lesson_need_learn(by["L5"]), "allowLearn=False 不可学"
    assert not lesson_need_learn(by["L6"]), "allowView=False 且未允许学习，不处理"

    # 4) 活动展开与必学判定（必学 / 跳过作业 / 试看 / 非必学 / 附加 / finishedActs / 已完成课程）
    course = {
        "finished": False,
        "sections": [
            {"courseSessions": [
                {"id": "a1", "sessionType": "video", "mustLearn": 1, "status": 0, "learnMode": 2},
                {"id": "a2", "sessionType": "video", "mustLearn": 1, "status": 1},
                {"id": "a3", "sessionType": "homework", "mustLearn": 1, "status": 0},
                {"id": "a4", "sessionType": "exam", "mustLearn": 1, "status": 0, "learnMode": -1},
                {"id": "a5", "sessionType": "doc", "mustLearn": 0, "status": 0},
                {"id": "a6", "sessionType": "doc", "mustLearn": 1, "status": 0, "plus": True},
                {"id": "a7", "sessionType": "teletext", "mustLearn": 1, "status": 0},
            ]},
            {"courseSessions": [
                {"id": "a8", "sessionType": "exam", "mustLearn": 1, "status": 0},
            ]},
        ],
        "courseStat": {"finishedActs": {"a7": 1}},
    }
    acts = flatten_activities(course)
    assert [a["id"] for a in acts] == ["a1", "a2", "a3", "a4", "a5", "a6", "a7", "a8"]
    assert [a["id"] for a in acts if act_need_learn(course, a)] == ["a1", "a8"]
    course_done = dict(course, finished=True)
    assert [a["id"] for a in acts if act_need_learn(course_done, a)] == []

    # 5) 活动详情完成判定 / 类型 / 扩展字段
    assert activity_finished({"status": 1})
    assert activity_finished({"activity": {"status": 1}})
    assert activity_finished({"finished": True})
    assert not activity_finished({"status": 0, "activity": {"status": 2}})
    assert activity_finished({"status": 0, "finishedActs": {"a1": 1}}, {"id": "a1", "status": 0})
    assert activity_finished({"status": 0}, {"id": "a2", "status": 1})
    assert not activity_finished(None)
    assert activity_type({"activity": {"sessionType": "Video"}}, {"sessionType": "doc"}) == "video"
    assert activity_type({}, {"sessionType": "Exam"}) == "exam"
    assert activity_ext({"activity": {"ext": {"duration": 600}}}) == {"duration": 600}
    assert activity_ext({"activity": {}}) == {}

    # 6) 题目解析：试卷题 & 视频内嵌弹题分组（过滤 section 说明项）
    detail = {"activity": {"sessionType": "video", "ext": {"examItems": [
        {"id": "s0", "itemType": "section", "typeName": "section", "workDuration": 0},
        {"id": "q1", "typeName": "单选题", "workDuration": 30, "options": [
            {"id": "o1"}, {"id": "o2", "right": True}]},
        {"id": "q2", "typeName": "多选题", "workDuration": "30", "options": [
            {"id": "o3", "right": True}, {"id": "o4", "right": True}, {"id": "o5"}]},
        {"id": "q3", "typeName": "单选题", "workDuration": 75, "options": [
            {"id": "o6"}, {"id": "o7"}]},
    ]}}}
    qs = exam_questions(detail)
    assert [q["id"] for q in qs] == ["q1", "q2", "q3"], qs
    assert qs[0]["right"] == ["o2"] and qs[1]["right"] == ["o3", "o4"]
    groups = video_question_groups(detail)
    assert sorted(groups.keys()) == ["30", "75"], groups
    assert len(groups["30"]) == 2
    assert pick_question_key(groups, 0.5) is None
    assert pick_question_key(groups, 31) == "30"
    assert pick_question_key(groups, 31, done_keys={"30"}) is None
    assert pick_question_key(groups, 80, done_keys={"30"}) == "75"

    # 7) 视频弹题作答：优先用 right 标记；失败轮换；无标记单选轮换 / 多选先全选
    assert build_video_question_answers(groups["30"], attempt=0) == [[1], [0, 1]]
    assert build_video_question_answers(groups["30"], attempt=1) == [[0], [1, 2]]
    assert build_video_question_answers(groups["75"], attempt=0) == [[0]]
    assert build_video_question_answers(groups["75"], attempt=1) == [[1]]
    q_multi = {"id": "q4", "typeName": "多选题", "options": [{"id": "a"}, {"id": "b"}, {"id": "c"}]}
    assert build_video_question_answers([q_multi], 0) == [[0, 1, 2]]
    assert build_video_question_answers([q_multi], 1) == [[1, 2]]
    assert build_video_question_answers([{"id": "q0", "options": []}], 0) == [[]]

    # 8) 试卷作答：right_map（交卷返还的正确答案）> right 标记 > 轮换猜测
    test_qs = [
        {"id": "q1", "type": "单选题", "options": [{"id": "o1"}, {"id": "o2"}]},
        {"id": "q2", "type": "多选题", "options": [{"id": "o3", "right": True}, {"id": "o4"}, {"id": "o5", "right": True}]},
        {"id": "q3", "type": "单选题", "options": [{"id": "o6"}, {"id": "o7"}]},
    ]
    a0 = build_test_answers(test_qs, right_map={"q3": ["o7"]}, attempt=0)
    assert a0 == [
        {"questionId": "q1", "answer": "o1"},
        {"questionId": "q2", "answer": "o3,o5"},
        {"questionId": "q3", "answer": "o7"},
    ], a0
    a1 = build_test_answers(test_qs, right_map={}, attempt=1)
    assert a1[0]["answer"] == "o2" and a1[2]["answer"] == "o7", a1
    a2 = build_test_answers(test_qs, right_map={"q1": ["o2"]}, attempt=0)
    assert a2[0]["answer"] == "o2"
    qm = [{"id": "q5", "typeName": "多选题", "options": [{"id": "a"}, {"id": "b"}, {"id": "c"}]}]
    assert [build_test_answers(qm, {}, i)[0]["answer"] for i in range(4)] == ["a,b,c", "a,b", "a,b,c", "a"]

    # 8.1) solved_map（题库/AI 求解结果）：优先级 right_map > right 标记 > solved_map > 猜测
    a4 = build_test_answers(test_qs, right_map={"q1": ["o2"]}, attempt=0,
                            solved_map={"q1": ["o1"], "q2": ["o4"], "q3": ["o6"]})
    assert a4 == [
        {"questionId": "q1", "answer": "o2"},       # right_map 最优先
        {"questionId": "q2", "answer": "o3,o5"},    # 平台下发的 right 标记优先于题库/AI 结果
        {"questionId": "q3", "answer": "o6"},       # 无 right 标记时用 solved_map
    ], a4

    # 8.2) 题干/选项文字提取（兼容平台字段名变化）
    assert option_id({"id": "o1"}) == "o1" and option_id({"optionId": "o9"}) == "o9" and option_id({}) == ""
    assert option_text({"content": "甲"}) == "甲" and option_text({"title": "乙"}) == "乙"
    assert option_text({"label": "丙"}) == "丙" and option_text({}) == ""
    qn = normalize_question({"id": "q9", "content": "题干文字", "typeName": "单选题", "options": [
        {"id": "a", "content": "选项甲"}, {"id": "b", "content": "选项乙", "right": True}]})
    assert qn["text"] == "题干文字" and qn["right"] == ["b"] and option_text(qn["options"][0]) == "选项甲"

    # 8.3) 题库 / AI 兜底求解（复用 core.quiz；遵循「答题来源」；AI 未配置或报错自动跳过）
    class _EngBank:
        settings = {"quiz_source": "题库优先 + AI兜底"}
        _bank = [("教育数字化对课堂教学的主要作用是？", "B")]

    assert solve_question_indices(_EngBank(), "教育数字化对课堂教学的主要作用是？", "radio",
                                  ["提升教学效率与质量", "取消教师讲课"]) == ([1], "题库")
    assert solve_question_indices(_EngBank(), "完全陌生的题目内容", "radio", ["甲", "乙"]) == (None, "")

    import core.quiz as quiz_mod
    _orig_ask = quiz_mod.ask_ai
    calls = {"ai": 0}

    def _fake_ask(settings, question, qtype, options, timeout=45.0):
        calls["ai"] += 1
        return [1]

    quiz_mod.ask_ai = _fake_ask
    try:
        class _EngOnlyBank:
            settings = {"quiz_source": "仅题库", "ai_base_url": "https://ai.test/v1", "ai_api_key": "k", "ai_model": "m"}
            _bank = []

        assert solve_question_indices(_EngOnlyBank(), "陌生题目", "radio", ["甲", "乙"]) == (None, "")
        assert calls["ai"] == 0, "仅题库模式不应调用 AI"

        class _EngAI:
            settings = {"quiz_source": "仅AI", "ai_base_url": "https://ai.test/v1", "ai_api_key": "k", "ai_model": "m"}
            _bank = [("陌生题目", "A")]

        assert solve_question_indices(_EngAI(), "陌生题目", "checkbox", ["甲", "乙", "丙"]) == ([1], "AI")
        assert calls["ai"] == 1, "仅AI 模式应调用 AI 且不走题库"

        errs = []

        def _bad_ask(*a, **k):
            raise RuntimeError("AI 接口返回 HTTP 401：bad key")

        quiz_mod.ask_ai = _bad_ask

        class _EngAI2:
            settings = {"quiz_source": "题库优先 + AI兜底", "ai_base_url": "https://ai.test/v1", "ai_api_key": "k", "ai_model": "m"}
            _bank = []

        assert solve_question_indices(_EngAI2(), "陌生题目", "radio", ["甲", "乙"], errs) == (None, "")
        assert errs and "401" in errs[0], errs
    finally:
        quiz_mod.ask_ai = _orig_ask

    # 8.4) DOM 兜底脚本常量存在且结构正确（实际点击逻辑在 e2e_qlteacher_test 的模拟试卷页验证）
    assert DOM_EXAM_JS.startswith("() =>") and "__groups" in DOM_EXAM_JS and "__optText" in DOM_EXAM_JS
    assert DOM_ANSWER_EXAM_JS.startswith("(args) =>") and "提交" in DOM_ANSWER_EXAM_JS
    assert "确定" in CONFIRM_EXAM_JS and "重新答题" in DOM_RETAKE_JS

    # 9) 交卷结果解析
    st, rm = parse_test_result({"code": 200, "data": {"actStatus": 1, "answers": {
        "q1": {"rightAnswer": "o2"}, "q2": {"rightAnswer": "o3,o5"}}}})
    assert st == 1 and rm == {"q1": ["o2"], "q2": ["o3", "o5"]}, (st, rm)
    st2, rm2 = parse_test_result({"data": {"actStatus": 0, "answers": [{"questionId": "q3", "rightAnswer": "o7"}]}})
    assert st2 == 0 and rm2 == {"q3": ["o7"]}
    assert parse_test_result(None) == (None, {})
    assert parse_test_result({"actStatus": "2"}) == (2, {})

    # 10) 平台识别：主站 / 播放页 iframe / 规则关键字覆盖
    class _P:
        url = "https://yxjc.qlteacher.com/project/cz2026/lesson/learn"
        frames = []

    class _F:
        url = "https://player.qlteacher.com/learning/abc"

    class _P2:
        url = "https://example.edu.cn/"
        frames = [_F()]

    class _P3:
        url = "https://example.edu.cn/"
        frames = []

    assert detect_qlteacher(_P()) is True
    assert detect_qlteacher(_P2()) is True
    assert detect_qlteacher(_P3()) is False
    assert detect_qlteacher(_P3(), {"qlteacher": {"url_keywords": ["example.edu.cn"]}}) is True

    # 11) 规则合并：改 rules.json → qlteacher 即可覆盖默认值（不内置浏览器，仅配置驱动）
    rules = _merge(DEFAULT_RULES, {"qlteacher": {"monitor_interval": 120, "exam_mode": "manual",
                                                 "api_learning": "/api/learning2"}})
    site = QlteacherSite("https://yxjc.qlteacher.com/project/cz2027/lesson/learn", rules)
    assert site.cfg["monitor_interval"] == 120 and site.cfg["exam_mode"] == "manual"
    assert site.cfg["api_learning"] == "/api/learning2"
    assert site.project_id == "cz2027"
    assert QlteacherSite("https://yxjc.qlteacher.com/project/cz2026/lesson/learn").cfg["monitor"] is True

    # 11.1) 取值优先级：rules.json 里显式改过的项 > 界面设置 > 内置默认（未改过的 rules 项不覆盖界面设置）
    class _E2:
        settings = {"ql_monitor_interval": 1800, "ql_exam_mode": "auto", "ql_monitor": True}

    s_default = QlteacherSite("https://yxjc.qlteacher.com/project/cz2026/lesson/learn")
    assert s_default._opt(_E2(), "ql_monitor_interval", "monitor_interval", 600) == 1800
    assert s_default._opt(_E2(), "ql_exam_mode", "exam_mode", "auto") == "auto"
    s_rules = QlteacherSite("https://yxjc.qlteacher.com/project/cz2026/lesson/learn", rules)
    assert s_rules._opt(_E2(), "ql_monitor_interval", "monitor_interval", 600) == 120
    assert s_rules._opt(_E2(), "ql_exam_mode", "exam_mode", "auto") == "manual"

    # 12) 引擎识别分发：qlteacher 优先于 ylxue
    class _E:
        def __init__(self):
            self.rules = _merge(DEFAULT_RULES, {})
            self.url = "https://yxjc.qlteacher.com/project/cz2026/lesson/learn"
            self.site = None
            self.logs = []

        def log(self, lvl, msg):
            self.logs.append((lvl, msg))

    e = _E()
    LearningEngine._detect_site(e, _P())
    assert isinstance(e.site, QlteacherSite), type(e.site)
    print("qlteacher logic ok")


async def test_qlteacher_robustness():
    """教师教育网健壮性：视频弹题卡住不无限提交、关闭监测时不误报完成、无活动可学不死循环。"""
    from core.site_qlteacher import QlteacherSite, ANSWER_VIDEO_QUESTION_JS

    class EngV(DummyEng):
        def __init__(self):
            super().__init__()
            self.settings = {"ql_monitor": False, "ql_monitor_interval": 0, "quiz_source": "仅题库"}
            self.answer_submits = 0
            self.dismiss_clicks = 0
            self.still = True

        async def _eval(self, frame, script, arg=None, default=None):
            if script == ANSWER_VIDEO_QUESTION_JS:
                self.answer_submits += 1
                return {"ok": True}
            if "!!document.querySelector('app-learning-video-question')" in script:
                return self.still
            if "ant-modal-close" in script:
                self.dismiss_clicks += 1
                return {"ok": True, "clicked": True}
            return default

        async def _finish_completed(self):
            self.logs.append(("info", "__finish_completed__"))

    site = QlteacherSite("https://yxjc.qlteacher.com/project/cz2026/lesson/learn")
    page = types.SimpleNamespace(main_frame=object(), url="https://player.qlteacher.com/learning/tok1")
    detail = {"activity": {"sessionType": "video", "ext": {"examItems": [
        {"id": "vq1", "typeName": "单选题", "workDuration": 2, "options": [
            {"id": "o1", "right": True}, {"id": "o2"}]}]}}}
    eng = EngV()
    q_state = {"done": set(), "attempts": {}}
    for _ in range(3):
        assert await site._answer_video_question(eng, page, detail, 3.0, q_state) is False
    assert eng.answer_submits == 3, eng.answer_submits
    assert "2" in q_state["skip"], q_state
    assert eng.dismiss_clicks == 1, eng.dismiss_clicks
    assert await site._answer_video_question(eng, page, detail, 3.0, q_state) is False
    assert eng.answer_submits == 3, "已跳过的弹题不应再重复提交"
    assert any("连续 3 次提交未通过" in m for _, m in eng.logs), eng.logs

    # 接口没有题目数据：不空提交，最多每 20 秒尝试一次关闭
    eng2 = EngV()
    q_state2 = {"done": set(), "attempts": {}}
    assert await site._answer_video_question(eng2, page, {"activity": {"ext": {}}}, 3.0, q_state2) is False
    assert eng2.answer_submits == 0 and eng2.dismiss_clicks == 1
    assert await site._answer_video_question(eng2, page, {"activity": {"ext": {}}}, 3.0, q_state2) is False
    assert eng2.dismiss_clicks == 1, "20 秒内不应反复尝试关闭/刷日志"

    # 有课程卡住且关闭监测 → 不误报完成，状态记为已停止；全部完成且关闭监测 → 正常标记完成
    site2 = QlteacherSite("https://yxjc.qlteacher.com/project/cz2026/lesson/learn")
    eng3 = EngV()
    assert await site2._monitor_wait(eng3, page, all_done=False) is False
    assert not any(m == "__finish_completed__" for _, m in eng3.logs), eng3.logs
    assert eng3.store.data.get("status") == "paused", eng3.store.data.get("status")
    assert any("仍有课程未完成" in m for _, m in eng3.logs), eng3.logs
    eng4 = EngV()
    assert await site2._monitor_wait(eng4, page) is False
    assert any(m == "__finish_completed__" for _, m in eng4.logs), eng4.logs

    # 课程没有可自动学的活动但平台仍显示未学完 → 返回 False（避免每轮当成功死循环）；平台说已完成则正常记账
    site3 = QlteacherSite("https://yxjc.qlteacher.com/project/cz2026/lesson/learn")

    async def fake_api_json(eng_, page_, method, url, body=None):
        return {"code": 200, "data": "https://player.qlteacher.com/learning/tok1"}, ""

    async def fake_goto(eng_, page_, url):
        return None

    site3._api_json = fake_api_json
    site3._goto = fake_goto
    lesson = {"id": "L9", "name": "只有作业的课程", "lessonLearnStatus": {"status": 0}}
    eng5 = EngV()
    eng5.store = ProgressStore("http://ql-robust.test/")  # 用独立网址隔离进度文件，避免影响其他用例

    async def course_homework(eng_, page_, token):
        return {"finished": False, "sections": [{"courseSessions": [
            {"id": "h1", "sessionType": "homework", "mustLearn": 1, "status": 0, "learnMode": 2}]}],
            "courseStat": {"finishedActs": {}}}

    site3._wait_course = course_homework
    r = await site3._study_lesson(eng5, page, lesson)
    assert r is False, r
    assert any("没有可自动学习的未完成活动" in m for _, m in eng5.logs), eng5.logs
    assert "ql:L9" not in eng5.store.data["done"]["course"]

    async def course_done(eng_, page_, token):
        return {"finished": True, "sections": [], "courseStat": {}}

    site3._wait_course = course_done
    r2 = await site3._study_lesson(eng5, page, lesson)
    assert r2 is True, r2
    assert eng5.store.data["done"]["course"].get("ql:L9"), eng5.store.data["done"]["course"]
    print("qlteacher robustness ok")


async def main():
    test_quiz_mapping()
    test_alook_js_patch()
    test_runlog_and_generic_cfg()
    test_qlteacher_logic()
    await test_qlteacher_robustness()
    await test_step_play_skipped_lesson()
    await test_step_my_course_with_skipped()
    await test_step_my_course_all_done()
    await test_step_center_skipped_training_not_complete()
    await test_rate_lock_keeps_1x()
    await test_fast_mode_success_and_fallback()
    await test_fast_finish_3s_tail()
    await test_fast_finish_clamped_tail()
    print("\nLOGIC TESTS ALL PASSED")


if __name__ == "__main__":
    asyncio.run(main())
