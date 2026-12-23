# -*- coding: utf-8 -*-
"""教师教育网：模拟手动登录后被带到主站 / 接口返回登录页 HTML 时的登录态恢复（无浏览器）。"""
import asyncio
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.site_qlteacher import QlteacherSite  # noqa: E402

TARGET = "https://yxjc.qlteacher.com/project/cz2026/lesson/learn"


class FakePage:
    def __init__(self, url):
        self.url = url

    def is_closed(self):
        return False


class FakeEng:
    def __init__(self):
        self.stop_event = threading.Event()
        self.pause_event = threading.Event()
        self._active_page = None
        self.status = []
        self.logs = []

    def _set_status(self, text):
        self.status.append(text)

    async def _wait_if_paused(self):
        return None

    async def _sleep(self, sec):
        return None

    def _pages(self):
        return []


def make_site(page, api_impl):
    site = QlteacherSite(TARGET)
    site.project_id = "cz2026"
    calls = {"goto": 0, "api": 0}

    async def fake_goto(eng, p, url):
        calls["goto"] += 1
        p.url = url

    async def fake_api(eng, p, method, url, body=None):
        calls["api"] += 1
        return api_impl(calls, p, url)

    site._goto = fake_goto
    site._api_json = fake_api
    return site, calls


def test_redirect_to_main_site_returns_to_course():
    page = FakePage("https://www.qlteacher.com/")
    eng = FakeEng()

    def api(calls, p, url):
        if p.url.startswith("https://yxjc.qlteacher.com/project/"):
            return {"code": 200, "data": []}, ""
        return None, "<!DOCTYPE html> <html lang=\"zh-cn\">"

    site, calls = make_site(page, api)
    ok = asyncio.run(site._ensure_login(eng, page))
    assert ok is True, "应回到课程页并识别登录成功"
    assert calls["goto"] >= 1 and page.url == TARGET
    assert calls["api"] >= 1
    print("redirect-to-main-site recover ok")


def test_html_login_response_refreshes_course_page():
    page = FakePage(TARGET)
    eng = FakeEng()
    state = {"html": 3}

    def api(calls, p, url):
        if p.url != TARGET:
            return None, "<!DOCTYPE html>"
        if state["html"] > 0:
            state["html"] -= 1
            return None, "<!DOCTYPE html> <html lang=\"zh-cn\">"
        return {"code": 200, "data": []}, ""

    site, calls = make_site(page, api)
    ok = asyncio.run(site._ensure_login(eng, page))
    assert ok is True, "接口返回 HTML 超阈值后应刷新课程页并识别成功"
    assert calls["goto"] >= 1, "应触发重新加载课程页"
    print("html-login-response refresh ok")


if __name__ == "__main__":
    test_redirect_to_main_site_returns_to_course()
    test_html_login_response_refreshes_course_page()
    print("QL LOGIN RECOVER TESTS ALL PASSED")
