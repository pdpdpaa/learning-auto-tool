# -*- coding: utf-8 -*-
"""统一工具合并测试：三模块配置/分流 + 界面模块切换联动（不启动浏览器）。"""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import core.paths as paths  # noqa: E402

_tmp = Path(tempfile.mkdtemp(prefix="zx_unified_"))
paths.data_dir = lambda: _tmp  # type: ignore

from core import config  # noqa: E402
from core.engine import LearningEngine  # noqa: E402
from core.site_qlteacher import QlteacherSite  # noqa: E402
from core.site_ylxue import YlxueSite  # noqa: E402


def test_config_modules():
    keys = config.module_keys()
    assert keys == ["ylxue", "qlteacher", "smartedu"], keys
    labels = config.module_choices()
    assert len(labels) == 3
    for k, lab in config.MODULES:
        assert config.module_label(k) == lab
        assert config.module_key_from_label(lab) == k
    assert config.module_default_url("ylxue") == "http://www.wfgyxx.cn/"
    assert "qlteacher.com" in config.module_default_url("qlteacher")
    assert "basic.smartedu.cn/training/" in config.module_default_url("smartedu")
    s = config.load_settings()
    assert s["module"] in keys and s["url_ylxue"].startswith("http")
    assert s["url_qlteacher"].startswith("http") and s["url_smartedu"].startswith("http")
    # 保存/读取往返：只保存当前模块网址并同步 course_url
    s["module"] = "smartedu"
    s["url_smartedu"] = "https://basic.smartedu.cn/training/2027jjsqpx"
    config.save_settings(s)
    s2 = config.load_settings()
    assert s2["module"] == "smartedu"
    assert s2["course_url"] == s2["url_smartedu"] == "https://basic.smartedu.cn/training/2027jjsqpx"
    assert s2["url_ylxue"] == "http://www.wfgyxx.cn/"
    print("unified config modules ok")


class _F:
    def __init__(self, url):
        self.url = url


class _P:
    def __init__(self, url, frames=None):
        self.url = url
        self.frames = [_F(u) for u in (frames or [])]


def test_engine_module_dispatch():
    def mk(mod, url):
        return LearningEngine({"module": mod, "course_url": url, "save_log": False},
                              rules=None, on_log=lambda l, m: None)
    # 公需课/专业课模块：ylxue 页面 → YlxueSite；非 ylxue 页面 → None（走通用）
    e = mk("ylxue", "http://www.wfgyxx.cn/")
    e._detect_site(_P("http://www.wfgyxx.cn/", ["https://plugservice-v3.ylxue.net/learning/center"]))
    assert isinstance(e.site, YlxueSite), type(e.site)
    e2 = mk("ylxue", "https://example.com/x")
    e2._detect_site(_P("https://example.com/x"))
    assert e2.site is None
    # 教师教育网模块：qlteacher 页面 → QlteacherSite
    e3 = mk("qlteacher", "https://yxjc.qlteacher.com/project/cz2026/lesson/learn")
    e3._detect_site(_P("https://yxjc.qlteacher.com/project/cz2026/lesson/learn"))
    assert isinstance(e3.site, QlteacherSite), type(e3.site)
    # 未选模块（auto 兼容）：qlteacher 页面在 ylxue 模块下不误判
    e4 = mk("ylxue", "https://yxjc.qlteacher.com/project/cz2026/lesson/learn")
    e4._detect_site(_P("https://yxjc.qlteacher.com/project/cz2026/lesson/learn"))
    assert e4.site is None, type(e4.site)
    print("engine module dispatch ok")


def test_ui_module_switch():
    (_tmp / "config.json").unlink(missing_ok=True)  # 用干净配置启动
    from main import App
    app = App()
    try:
        app.withdraw()
        # 初始 ylxue → 默认昌邑
        assert app._current_module() == "ylxue"
        assert app.entry_url.get().startswith("http://www.wfgyxx.cn")
        # 切到教师教育网：网址自动换成 qlteacher 默认
        app.opt_module.set(config.module_label("qlteacher"))
        app._on_module_change()
        assert app._current_module() == "qlteacher"
        assert "qlteacher.com" in app.entry_url.get()
        assert app.mode_frame.winfo_manager() == "", "教师教育网模块不应显示学习模式"
        # 切到暑期研修：网址换成 smartedu 默认，检测按钮可用，统计卡片改为学时口径
        app.opt_module.set(config.module_label("smartedu"))
        app._on_module_change()
        assert app._current_module() == "smartedu"
        assert "basic.smartedu.cn/training/" in app.entry_url.get()
        assert str(app.btn_detect.cget("state")) == "normal"
        assert app.mode_frame.winfo_manager() == "", "暑期研修模块不应显示学习模式"
        assert list(app.stat_labels.keys()) == ["recognized", "studied", "cap", "percent"], app.stat_labels
        assert [t.cget("text") for t, _ in app.stat_cells] == ["已认定学时", "已学习学时", "总学时", "完成进度"]
        class _Snap:
            overall_recognized = 4.36
            overall_studied = 4.60
            overall_cap = 10.0
        app._handle_progress(_Snap())
        assert [v.cget("text") for _, v in app.stat_cells] == ["4.36", "4.60", "10", "44%"], [v.cget("text") for _, v in app.stat_cells]
        # 改网址后切走再切回，记住每个模块自己的网址
        app.entry_url.delete(0, "end")
        app.entry_url.insert(0, "https://basic.smartedu.cn/training/2027jjsqpx")
        app.opt_module.set(config.module_label("ylxue"))
        app._on_module_change()
        assert app.entry_url.get().startswith("http://www.wfgyxx.cn")
        assert app.mode_frame.winfo_manager() == "grid", "公需课/专业课模块应显示学习模式"
        assert list(app.stat_labels.keys()) == ["video", "quiz", "reading", "checkin"], app.stat_labels
        app.opt_module.set(config.module_label("smartedu"))
        app._on_module_change()
        assert app.entry_url.get() == "https://basic.smartedu.cn/training/2027jjsqpx"
        # 收集设置：模块、余量、静音、学习模式等字段齐全
        app.opt_buffer.set("0.15")
        s = app._collect_settings()
        assert s["module"] == "smartedu" and abs(float(s["buffer"]) - 0.15) < 1e-6
        assert s["url_smartedu"] == "https://basic.smartedu.cn/training/2027jjsqpx"
        assert s["course_url"] == s["url_smartedu"]
        assert s["url_ylxue"] == "http://www.wfgyxx.cn/"
        print("ui module switch ok")
    finally:
        try:
            app.destroy()
        except Exception:
            pass


def test_smartedu_stop_during_resolve():
    """暑期研修专题解析阶段点「停止」：不再创建引擎/启动学习，状态回到已停止。"""
    import threading
    import time
    import main as m

    (_tmp / "config.json").unlink(missing_ok=True)
    gate = threading.Event()
    calls = {"run": 0}

    class _FakeMeta:
        train_title = "测试专题"
        short_name = "testtopic"
        modules = []
        total_cap = 10.0

    class _FakeEngine:
        def __init__(self, *a, **k):
            pass

        def run(self):
            calls["run"] += 1

        def request_stop(self):
            pass

        def set_paused(self, p):
            pass

    def _fake_resolve(url, log=None, **kw):
        if log:
            log("info", "fake resolve")
        gate.wait(5)
        return _FakeMeta()

    old_resolve, old_engine = m.sm_discover.resolve_meta, m.SmStudyEngine
    m.sm_discover.resolve_meta = _fake_resolve
    m.SmStudyEngine = _FakeEngine
    app = m.App()
    try:
        app.withdraw()
        app.opt_module.set(config.module_label("smartedu"))
        app._on_module_change()
        app.start_study()
        t0 = time.time()
        while not app.running and time.time() - t0 < 3:
            app.update()
            time.sleep(0.02)
        assert app.running and app.engine is None, "专题解析期间引擎尚未创建"
        app.stop_study()
        assert app._stop_requested
        assert str(app.btn_stop.cget("state")) == "disabled"
        gate.set()
        app.worker_thread.join(timeout=5)
        for _ in range(30):
            app.update()
            time.sleep(0.02)
        assert calls["run"] == 0, "停止后不应再启动引擎"
        assert not app.running and app.engine is None
        assert app._sm_result is None
        assert app.status_badge.cget("text") == "已停止", app.status_badge.cget("text")
        print("smartedu stop during resolve ok")
    finally:
        m.sm_discover.resolve_meta, m.SmStudyEngine = old_resolve, old_engine
        try:
            # 让 CTk 内部的 after 回调（DPI/标题栏图标）先跑完再销毁，避免测试输出 Tcl 噪音
            for _ in range(25):
                app.update()
                time.sleep(0.02)
            app._closing = True
            app.destroy()
        except Exception:
            pass


if __name__ == "__main__":
    test_config_modules()
    test_engine_module_dispatch()
    test_ui_module_switch()
    test_smartedu_stop_during_resolve()
    print("\nUNIFIED TESTS ALL PASSED")
