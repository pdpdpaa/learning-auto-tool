# -*- coding: utf-8 -*-
"""潍坊市专业技术人员继续教育平台（ylxue / 亿学云插件版）专用学习流程。

适配站点特征：
- 主站为 Vue SPA（如 www.wfgyxx.cn 及潍坊各区县同类站点），学习中心 / 我的课程 / 播放页
  均通过 iframe 嵌入 plugservice-v3.ylxue.net 的插件页面；
- 登录为 iframe 账号密码 + 图形验证码（ddddocr 识别）；
- 培训卡片含「学习进度 xx%」「查看课程 / 开始选课」按钮；
- 课程卡片列表（.item）+ 进度（.el-progress aria-valuenow）；
- 播放页课程列表（#listClasses .item，已学完带 .finished 类），视频为原生 <video>。
"""
import asyncio
import base64
import re
import time
from urllib.parse import urlparse, parse_qs

_ocr = None


def _get_ocr():
    global _ocr
    if _ocr is None:
        import ddddocr
        _ocr = ddddocr.DdddOcr(show_ad=False)
    return _ocr


def _short(s, n=36):
    s = re.sub(r"\s+", " ", s or "").strip()
    return s if len(s) <= n else s[: n - 1] + "…"


def _norm_title(s):
    return re.sub(r"\s+", "", (s or "")).lower()


def _fmt(sec):
    sec = int(max(0, sec or 0))
    h, m, s = sec // 3600, (sec % 3600) // 60, sec % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def detect_ylxue(page, rules=None) -> bool:
    """是否为亿学云（ylxue）插件版继续教育平台（域名不限于潍坊，按插件特征 + 可配置关键字识别）。"""
    kw = ((rules or {}).get("ylxue") or {}).get("url_keywords") or ["wfgyxx", "ylxue"]
    kw = [str(k).lower() for k in kw if str(k).strip()]
    try:
        for f in page.frames:
            u = (getattr(f, "url", "") or "").lower()
            if "plugservice" in u and "ylxue" in u:
                return True
            if any(k in u for k in kw) and ("learning/" in u or "user/login" in u):
                return True
    except Exception:
        pass
    try:
        u = (page.url or "").lower()
        if any(k in u for k in kw):
            return True
    except Exception:
        pass
    return False


# ============================================================
# 页面 JS
# ============================================================

_JS_VIS = r"""
  const __clean = (s) => (s || '').replace(/\s+/g, ' ').trim();
  const __vis = (el) => {
    if (!el) return false;
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return false;
    const s = getComputedStyle(el);
    return !(s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity || '1') === 0);
  };
"""

JS_CLICK_BUTTON = (r"""(args) => {
  __VIS__
  const texts = args.texts || [];
  const cands = [];
  for (const el of document.querySelectorAll("button, a, span, div, li")) {
    if (!__vis(el)) continue;
    const t = __clean(el.innerText || el.value || '');
    if (!texts.includes(t)) continue;
    let inner = false;
    for (const ch of el.querySelectorAll("button, a, span, div, li")) {
      if (__vis(ch) && texts.includes(__clean(ch.innerText || ''))) { inner = true; break; }
    }
    if (inner) continue;
    const btn = el.closest('button') || el;
    if (btn.disabled || btn.getAttribute('aria-disabled') === 'true') continue;
    let d = 0, n = el; while (n && n !== document.body) { d++; n = n.parentElement; }
    cands.push({el: btn, d: d});
  }
  if (!cands.length) return {clicked: false};
  cands.sort((a, b) => b.d - a.d);
  cands[0].el.scrollIntoView({block: 'center'});
  cands[0].el.click();
  return {clicked: true};
}""").replace("__VIS__", _JS_VIS)

JS_CENTER_CARDS = (r"""(args) => {
  __VIS__
  args = args || {};
  const viewTexts = args.viewTexts || ['查看课程', '进入学习', '去学习', '查看培训班'];
  const selectTexts = args.selectTexts || ['开始选课', '继续选课', '去选课', '立即选课', '开始报名', '去报名', '立即报名', '继续报名'];
  const actionTexts = viewTexts.concat(selectTexts);
  const cards = [];
  const seen = new Set();
  for (const btn of document.querySelectorAll("button, a, [role='button']")) {
    if (!__vis(btn)) continue;
    const btxt = __clean(btn.innerText || '');
    if (!actionTexts.includes(btxt)) continue;
    let node = btn.parentElement, card = null;
    for (let i = 0; i < 8 && node && node !== document.body; i++, node = node.parentElement) {
      const t = __clean(node.innerText || '');
      if (t.length < 700 && (t.includes('学习进度') || t.includes('已选课时') || t.includes('报名截止') || t.includes('培训截止'))) { card = node; break; }
    }
    if (!card || seen.has(card)) continue;
    seen.add(card);
    const ctext = __clean(card.innerText || '');
    let title = '';
    const tEl = card.querySelector('.title, .name, .training-name, .training-title, h3, h4');
    if (tEl) title = __clean(tEl.innerText || '');
    if (!title) {
      const m = ctext.match(/^(.*?)(?:欢迎学员|报名截止|培训截止|已选学时|学习进度)/);
      title = m ? __clean(m[1]) : ctext.slice(0, 50);
    }
    const pm = ctext.match(/学习进度[：:\s]*([\d.]+)\s*%/);
    const pct = pm ? Math.round(parseFloat(pm[1])) : null;
    const btns = Array.from(card.querySelectorAll('button, a, [role="button"]')).filter(__vis).map(b => __clean(b.innerText || ''));
    cards.push({title: title, pct: pct,
                hasView: btns.some(x => viewTexts.includes(x)),
                hasSelect: btns.some(x => selectTexts.includes(x)), btns: btns});
  }
  const tabs = [];
  const tabSeen = new Set();
  const addTab = (el) => {
    if (!el || !__vis(el)) return;
    if (el.children.length > 0) return;
    const t = __clean(el.innerText || '');
    if (!t || t.length > 10 || tabSeen.has(t)) return;
    if (viewTexts.includes(t) || selectTexts.includes(t)) return;
    const cls = (typeof el.className === 'string' ? el.className : '');
    const pcls = el.parentElement && typeof el.parentElement.className === 'string' ? el.parentElement.className : '';
    tabSeen.add(t);
    tabs.push({t: t, active: /active|selected|current/i.test(cls) || /active|selected|current/i.test(pcls)});
  };
  const scanBox = (box) => {
    if (!box) return;
    for (const el of box.querySelectorAll(
      ".items > .item, .items > span, .items > a, .items > li, .el-tabs__item, [role='tab'], .tab-item, .tabs-item, .tab-title")) {
      addTab(el);
    }
  };
  for (const box of document.querySelectorAll(".section, .sub-filter, .filter, .tabs, .tab, .nav, [class*='tab-'], [class*='filter']")) {
    scanBox(box);
  }
  for (const el of document.querySelectorAll(".el-tabs__item, [role='tab'], .tab-item, .tabs-item, .tab-title, .category-item")) {
    addTab(el);
  }
  return {cards: cards, tabs: tabs};
}""").replace("__VIS__", _JS_VIS)

JS_CLICK_VIEW = (r"""(args) => {
  __VIS__
  const want = args.title || '';
  const viewTexts = args.viewTexts || ['查看课程', '进入学习', '去学习', '查看培训班'];
  for (const btn of document.querySelectorAll("button, a, [role='button']")) {
    if (!__vis(btn)) continue;
    if (!viewTexts.includes(__clean(btn.innerText || ''))) continue;
    let node = btn.parentElement, card = null;
    for (let i = 0; i < 8 && node && node !== document.body; i++, node = node.parentElement) {
      const t = __clean(node.innerText || '');
      if (t.length < 700 && (t.includes('学习进度') || t.includes('已选课时') || t.includes('报名截止') || t.includes('培训截止'))) { card = node; break; }
    }
    if (!card) continue;
    let title = '';
    const tEl = card.querySelector('.title, .name, .training-name, .training-title, h3, h4');
    if (tEl) title = __clean(tEl.innerText || '');
    if (!title) continue;
    if (title !== want && !title.includes(want) && !want.includes(title)) continue;
    btn.scrollIntoView({block: 'center'});
    btn.click();
    return {clicked: true, title: title};
  }
  return {clicked: false};
}""").replace("__VIS__", _JS_VIS)

JS_COURSE_CARDS = (r"""() => {
  __VIS__
  const cards = [];
  for (const el of document.querySelectorAll('.item')) {
    if (!__vis(el)) continue;
    const titleEl = el.querySelector('.title');
    if (!titleEl) continue;
    const progEl = el.querySelector('.el-progress');
    let pct = -1;
    if (progEl) {
      const v = progEl.getAttribute('aria-valuenow');
      if (v !== null && v !== '' && !isNaN(parseInt(v, 10))) pct = parseInt(v, 10);
    }
    const text = __clean(el.innerText || '');
    if (pct < 0) {
      const m = text.match(/([\d.]+)\s*%/);
      if (m) pct = Math.round(parseFloat(m[1]));
    }
    cards.push({idx: cards.length, title: __clean(titleEl.innerText || ''), pct: pct, text: text.slice(0, 120)});
  }
  return cards;
}""").replace("__VIS__", _JS_VIS)

JS_CLICK_COURSE = (r"""(args) => {
  __VIS__
  const want = args.title || '';
  for (const el of document.querySelectorAll('.item')) {
    if (!__vis(el)) continue;
    const titleEl = el.querySelector('.title');
    if (!titleEl) continue;
    const t = __clean(titleEl.innerText || '');
    if (t !== want && !t.includes(want) && !want.includes(t)) continue;
    el.scrollIntoView({block: 'center'});
    el.click();
    return {clicked: true, title: t};
  }
  return {clicked: false};
}""").replace("__VIS__", _JS_VIS)

_LESSON_SEL = "#listClasses .item, .class-list .item, .lesson-list .item, .catalog-list .item, .list-classes .item"

JS_LESSONS = (r"""() => {
  const SEL = "__SEL__";
  const vis = (el) => {
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.display !== 'none';
  };
  const items = Array.from(document.querySelectorAll(SEL));
  return items.filter(vis).map((el, i) => {
    const txt = (el.innerText || '').replace(/\s+/g, ' ').trim();
    return {
      idx: i, id: el.id || ('lesson_' + i),
      finished: el.classList.contains('finished') || /已学完|已完成/.test(txt),
      active: el.classList.contains('active') || /playing|current/.test(typeof el.className === 'string' ? el.className : ''),
      text: txt.slice(0, 100)
    };
  });
}""").replace("__SEL__", _LESSON_SEL)

JS_CLICK_LESSON = (r"""(args) => {
  const SEL = "__SEL__";
  const items = Array.from(document.querySelectorAll(SEL));
  for (const el of items) {
    if ((el.id || '') === args.id) {
      el.scrollIntoView({block: 'center'});
      el.click();
      return {clicked: true};
    }
  }
  return {clicked: false};
}""").replace("__SEL__", _LESSON_SEL)

JS_PLAY_TITLE = r"""() => {
  const clean = (s) => (s || '').replace(/\s+/g, ' ').trim();
  const sels = ['.player-panel .title', '.course-title', '.player-container .title', '.course-info .title'];
  for (const s of sels) {
    const el = document.querySelector(s);
    if (el && clean(el.innerText)) return clean(el.innerText);
  }
  const lines = (document.body.innerText || '').split('\n').map(clean).filter(Boolean);
  const i = lines.indexOf('返回');
  if (i >= 0 && lines[i + 1]) return lines[i + 1];
  return document.title || '';
}"""

JS_VIDEO_STATE = r"""() => {
  const vids = Array.from(document.querySelectorAll('video'));
  if (!vids.length) return {exists: false};
  let v = vids[0], bestArea = 0;
  vids.forEach(x => { const r = x.getBoundingClientRect(); const a = r.width * r.height; if (a > bestArea) { bestArea = a; v = x; } });
  const d = (typeof v.duration === 'number' && isFinite(v.duration)) ? v.duration : 0;
  const t = (typeof v.currentTime === 'number' && isFinite(v.currentTime)) ? v.currentTime : 0;
  return {exists: true, t: t, d: d, paused: !!v.paused, ended: !!v.ended,
          rate: v.playbackRate || 1, muted: !!v.muted, readyState: v.readyState || 0,
          error: v.error ? v.error.code : 0};
}"""

JS_VIDEO_CTRL = r"""(args) => {
  const vids = Array.from(document.querySelectorAll('video'));
  if (!vids.length) return {ok: false};
  let v = vids[0], bestArea = 0;
  vids.forEach(x => { const r = x.getBoundingClientRect(); const a = r.width * r.height; if (a > bestArea) { bestArea = a; v = x; } });
  if (args.op === 'pause') { try { v.pause(); } catch (e) {} return {ok: true}; }
  try { if (typeof args.mute === 'boolean') v.muted = args.mute; } catch (e) {}
  try { if (args.speed) v.playbackRate = args.speed; } catch (e) {}
  if (args.op === 'play') {
    try { const p = v.play(); if (p && p.catch) p.catch(() => {}); } catch (e) {}
  }
  return {ok: true, paused: !!v.paused, rate: v.playbackRate || 1, muted: !!v.muted};
}"""

# 极速模式：0 = 直接拉到视频结尾（currentTime = duration）触发 ended；也可设 >0 表示跳到末尾前 N 秒
FAST_TAIL_SECONDS = 0.0
# Alook 模式：ylxue 播放器脚本里「最后 120 秒内禁止向前跳转」的风控分支特征串
_ALOOK_JS_PATTERN = "**/MyPlayer*.js"
_ALOOK_GUARD_SNIPPET = "if(k.value&&!M.showSpeedOptions){"


def _patch_myplayer_js(body: str):
    """把 MyPlayer 脚本中「最后 2 分钟内禁止快进」的分支条件替换为 if(false)。
    返回 (改写后的脚本, 是否发生了改写)。脚本版本变化未匹配时不改动、原样返回。"""
    if body and _ALOOK_GUARD_SNIPPET in body:
        return body.replace(_ALOOK_GUARD_SNIPPET, "if(false){", 1), True
    return body, False
JS_SEEK_END = r"""(args) => {
  const vids = Array.from(document.querySelectorAll('video'));
  if (!vids.length) return {ok: false, reason: 'no_video'};
  let v = vids[0], bestArea = 0;
  vids.forEach(x => { const r = x.getBoundingClientRect(); const a = r.width * r.height; if (a > bestArea) { bestArea = a; v = x; } });
  const d = (typeof v.duration === 'number' && isFinite(v.duration)) ? v.duration : 0;
  if (!d) return {ok: false, reason: 'no_duration'};
  const off = (typeof args.offset === 'number') ? args.offset : 0.0;
  let target = d - off;
  if (args.not_before && args.not_before > target) target = args.not_before;  // 只往后跳，不回退
  if (target < 0) target = 0;
  try { v.muted = true; } catch (e) {}
  try { v.currentTime = target; } catch (e) { return {ok: false, reason: String(e)}; }
  try { const p = v.play(); if (p && p.catch) p.catch(() => {}); } catch (e) {}
  return {ok: true, t: v.currentTime, d: d, paused: !!v.paused, ended: !!v.ended};
}"""

JS_CLICK_LOGIN_ENTRY = r"""() => {
  const clean = (s) => (s || '').replace(/\s+/g, ' ').trim();
  const vis = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.display !== 'none' && s.visibility !== 'hidden'; };
  const texts = ['登录 / 注册', '登录/注册', '登录', '请登录'];
  const cands = [];
  for (const el of document.querySelectorAll("span.btn-item, .btn-item, .nav-item, a, button, span, div, li")) {
    if (!vis(el)) continue;
    const t = clean(el.innerText || '');
    if (!texts.includes(t)) continue;
    let inner = false;
    for (const ch of el.querySelectorAll('*')) {
      if (ch !== el && vis(ch) && clean(ch.innerText || '') === t) { inner = true; break; }
    }
    if (inner) continue;
    let d = 0, n = el; while (n && n !== document.body) { d++; n = n.parentElement; }
    cands.push({el: el, t: t, d: d});
  }
  if (!cands.length) return {clicked: false};
  cands.sort((a, b) => b.d - a.d);
  const c = cands[0];
  c.el.scrollIntoView({block: 'center'});
  c.el.click();
  return {clicked: true, text: c.t};
}"""

JS_CLOSE_NOTICE = r"""(args) => {
  const texts = args.texts || [];
  for (const el of document.querySelectorAll('button, span, div, a')) {
    if (el.children.length > 1) continue;
    const t = (el.innerText || '').trim();
    if (!texts.includes(t)) continue;
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) continue;
    const btn = el.closest('button') || el;
    btn.click();
    return {clicked: true, text: t};
  }
  return {clicked: false};
}"""

JS_LOGIN_STATE = r"""() => {
  const clean = (s) => (s || '').replace(/\s+/g, ' ').trim();
  const vis = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.display !== 'none' && s.visibility !== 'hidden'; };
  const body = document.body ? clean(document.body.innerText) : '';
  let loggedOut = ['登录 / 注册', '登录/注册', '请登录', '请先登录'].some(t => body.includes(t));
  if (!loggedOut) {
    // 顶部仍存在「登录」/「登录 / 注册」入口按钮也视为未登录
    for (const el of document.querySelectorAll('span.btn-item, .btn-item, .nav-item, a, button')) {
      if (!vis(el)) continue;
      if (/^(登录\s*\/\s*注册|登录|请登录)$/.test(clean(el.innerText || ''))) { loggedOut = true; break; }
    }
  }
  return {loggedOut: loggedOut, url: location.href, title: document.title};
}"""

JS_FILL_LOGIN = r"""(args) => {
  const setVal = (el, val) => {
    const proto = HTMLInputElement.prototype;
    const desc = Object.getOwnPropertyDescriptor(proto, 'value');
    if (desc && desc.set) desc.set.call(el, val); else el.value = val;
    el.dispatchEvent(new Event('input', {bubbles: true}));
    el.dispatchEvent(new Event('change', {bubbles: true}));
  };
  const vis = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.display !== 'none'; };
  const visInputs = Array.from(document.querySelectorAll('input')).filter(vis);
  const pw = visInputs.find(i => i.type === 'password');
  if (!pw) return {ok: false, reason: 'no password'};
  const user = visInputs.find(i => i !== pw && ['text', 'tel', 'email'].includes(i.type) && /手机|账号|身份证|用户/.test(i.placeholder || ''));
  if (!user) return {ok: false, reason: 'no username'};
  setVal(user, args.username || '');
  setVal(pw, args.password || '');
  return {ok: true, userPh: user.placeholder || '', pwPh: pw.placeholder || ''};
}"""

JS_FILL_CAPTCHA = r"""(args) => {
  const vis = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.display !== 'none'; };
  const visInputs = Array.from(document.querySelectorAll('input')).filter(vis);
  const cap = visInputs.find(i => /验证码/.test(i.placeholder || ''));
  if (!cap) return {ok: false};
  const desc = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value');
  if (desc && desc.set) desc.set.call(cap, args.code || ''); else cap.value = args.code || '';
  cap.dispatchEvent(new Event('input', {bubbles: true}));
  cap.dispatchEvent(new Event('change', {bubbles: true}));
  return {ok: true};
}"""

JS_CLICK_TEXT_EXACT = r"""(args) => {
  const texts = args.texts || [];
  const vis = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.display !== 'none'; };
  for (const el of document.querySelectorAll('button, a, span, div')) {
    if (!vis(el)) continue;
    if (el.children.length > 1) continue;
    const t = (el.innerText || '').trim();
    if (!texts.includes(t)) continue;
    const btn = el.closest('button') || el;
    btn.scrollIntoView({block: 'center'});
    btn.click();
    return {clicked: true, text: t};
  }
  return {clicked: false};
}"""


class YlxueSite:
    DEFAULT_CFG = {
        "url_keywords": ["wfgyxx", "ylxue"],
        "center_tabs": ["专业课", "公需课"],
        "view_texts": ["查看课程", "进入学习", "去学习", "查看培训班"],
        "select_texts": ["开始选课", "继续选课", "去选课", "立即选课", "开始报名", "去报名", "立即报名", "继续报名"],
    }

    def __init__(self, url: str, rules: dict = None):
        p = urlparse(url or "")
        self.base = f"{p.scheme}://{p.netloc}" if p.netloc else "http://www.wfgyxx.cn"
        self.host = (p.netloc or "www.wfgyxx.cn").lower()
        cfg = dict(self.DEFAULT_CFG)
        for k, v in (((rules or {}).get("ylxue") or {}).items()):
            if v:
                cfg[k] = v
        self.cfg = cfg

        self.tid_done = set()
        self.local_done_courses = set()      # 本地已确认学完的课程标题
        self.completed_training_titles = set()
        self.current_mycourse_title = ""
        self.pending_view_title = ""
        self.tried_courses = set()
        self.skipped_lessons = set()
        self.skipped_course_titles = set()     # 仍有课时未标记完成而放弃的课程（规范化标题）
        self.skipped_training_titles = set()   # 含放弃课程、无法 100% 完成的培训班标题
        self.empty_mycourse_counts = {}        # 培训课程列表为空的次数（防止空列表来回跳转）
        self.lesson_retries = {}
        self.lesson_reloads = {}
        self.fast_tried = set()                # 已尝试过极速模式的课时（失败后不再重复尝试）
        self.alook_patched = False
        self._alook_logged = False
        self.view_click_fails = {}
        self.last_center_summary = ""
        self.idle_logged = False
        self.saw_any_selected_training = False
        self.rate_locked = False

    # ---------------- 基础工具 ----------------
    async def _install_alook_route(self, eng):
        """Alook 模式：拦截 ylxue 播放器脚本 MyPlayer*.js，去掉「最后 120 秒内禁止向前跳转」
        的前端风控分支（实测未处理时跳到末尾前 3 秒会被拉回到 时长-120 秒）。
        与 Alook 用自带播放器绕过网页脚本同一思路；是否记为学完仍由网站自身决定。"""
        if self.alook_patched:
            return
        ctx = getattr(eng, "_context", None)
        if ctx is None:
            return
        self.alook_patched = True

        async def handler(route):
            try:
                resp = await route.fetch()
                body, patched = _patch_myplayer_js(await resp.text())
                await route.fulfill(response=resp, body=body)
                if patched and not self._alook_logged:
                    self._alook_logged = True
                    eng.log("info", "Alook 模式已生效：已移除播放器“最后 2 分钟内禁止快进”的前端限制")
            except Exception:
                try:
                    await route.continue_()
                except Exception:
                    pass

        try:
            await ctx.route(_ALOOK_JS_PATTERN, handler)
        except Exception as e:
            eng.log("warn", f"Alook 模式挂载失败，将按原播放器规则运行：{_short(str(e), 80)}")

    async def _eval(self, frame, script, arg=None, default=None):
        try:
            if arg is None:
                return await frame.evaluate(script)
            return await frame.evaluate(script, arg)
        except Exception:
            return default

    async def _close_notices(self, eng, page):
        for _ in range(4):
            clicked = False
            try:
                frames = list(page.frames)
            except Exception:
                return
            for f in frames:
                try:
                    u = (f.url or "").lower()
                except Exception:
                    continue
                if "notice" in u and "plugservice" in u:
                    res = await self._eval(f, JS_CLOSE_NOTICE, {"texts": ["关闭", "我知道了"]})
                    if res and res.get("clicked"):
                        clicked = True
                        await asyncio.sleep(0.5)
            if not clicked:
                return
            await asyncio.sleep(0.4)

    async def _frame_with_text(self, eng, page, keyword, timeout=20.0, min_len=25):
        deadline = time.time() + timeout
        while time.time() < deadline:
            if eng.stop_event.is_set():
                return None
            for f in eng._frames(page):
                try:
                    if keyword in (f.url or ""):
                        n = await f.evaluate(
                            "() => document.body ? (document.body.innerText || '').trim().length : 0",
                            )
                        if n and n >= min_len:
                            return f
                except Exception:
                    pass
            await asyncio.sleep(0.4)
        return None

    async def _frame_present(self, eng, page, keyword, timeout=15.0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            if eng.stop_event.is_set():
                return False
            for f in eng._frames(page):
                try:
                    if keyword in (f.url or ""):
                        return True
                except Exception:
                    pass
            await asyncio.sleep(0.4)
        return False

    async def _wait_url(self, eng, page, keyword, timeout=12.0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                if keyword in (page.url or ""):
                    return True
            except Exception:
                return False
            await asyncio.sleep(0.3)
        return False

    async def _goto(self, eng, page, url, wait_frame=None, timeout=25.0):
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        except Exception as e:
            eng.log("warn", f"打开页面较慢：{_short(str(e), 70)}")
        await asyncio.sleep(1.0)
        await self._close_notices(eng, page)
        if wait_frame:
            return await self._frame_with_text(eng, page, wait_frame, timeout=timeout)
        return True

    async def _goto_center(self, eng, page):
        self.current_mycourse_title = ""
        await self._goto(eng, page, self.base + "/studyCenter", wait_frame="learning/center", timeout=25)

    async def _goto_my_course(self, eng, page, tid):
        url = self.base + "/studyCenter/myCourse" + (f"?tid={tid}" if tid else "")
        await self._goto(eng, page, url, wait_frame="learning/myCourse", timeout=25)

    # ---------------- 登录 ----------------
    async def _is_logged_in(self, eng, page) -> bool:
        st = await self._eval(page.main_frame, JS_LOGIN_STATE, default=None)
        if not st:
            return False
        return not st.get("loggedOut")

    async def _find_login_frame(self, eng, page):
        for f in eng._frames(page):
            try:
                if "user/login" not in (f.url or ""):
                    continue
                n = await f.evaluate("""() => {
                  const vis = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.display !== 'none'; };
                  return Array.from(document.querySelectorAll('input')).filter(vis).length;
                }""")
                if n and n >= 3:
                    return f
            except Exception:
                pass
        return None

    async def _login_frame_visible(self, eng, page) -> bool:
        return (await self._find_login_frame(eng, page)) is not None

    async def _ensure_login(self, eng, page) -> bool:
        if await self._is_logged_in(eng, page) and not await self._login_frame_visible(eng, page):
            return True

        # 先回首页并关公告
        try:
            if "studyCenter" in (page.url or "") or "/userCenter" in (page.url or ""):
                await page.goto(self.base + "/", wait_until="domcontentloaded", timeout=60000)
                await asyncio.sleep(1.5)
        except Exception:
            pass
        await self._close_notices(eng, page)
        if await self._is_logged_in(eng, page):
            return True

        username = (eng.settings.get("username") or "").strip()
        password = (eng.settings.get("password") or "").strip()
        manual_only = str(eng.settings.get("login_mode", "") or "").startswith("手动")

        if manual_only:
            eng.log("info", "手动登录模式：请在浏览器窗口中完成登录（账号密码/图形验证码/扫码均可），登录成功后程序自动继续")
            try:
                if await self._find_login_frame(eng, page) is None:
                    await page.evaluate(JS_CLICK_LOGIN_ENTRY)
            except Exception:
                pass
        elif username and password:
            eng.log("info", "检测到登录页，正在自动登录（账号 + 密码 + 图形验证码识别）…")
            # 若登录框已打开（如用户手动点开或会话失效重登），不再重复点击「登录 / 注册」
            lf = await self._find_login_frame(eng, page)
            if lf is None:
                # 点击顶部「登录 / 注册」（取最内层、绑定点击事件的元素；潍坊/坊子等同类站点通用）
                try:
                    res = await page.evaluate(JS_CLICK_LOGIN_ENTRY)
                    if not (res and res.get("clicked")):
                        eng.log("warn", "未找到页面上的「登录 / 注册」入口，将等待手动登录")
                except Exception:
                    pass
                deadline = time.time() + 10
                while time.time() < deadline and not eng.stop_event.is_set():
                    lf = await self._find_login_frame(eng, page)
                    if lf:
                        break
                    await asyncio.sleep(0.4)

            if lf is not None:
                filled = await self._eval(lf, JS_FILL_LOGIN, {"username": username, "password": password})
                if filled and filled.get("ok"):
                    # 找验证码图片（弹窗可能有过渡动画/图片稍晚渲染，最多等 6 秒）
                    cap = None
                    for _wy in range(15):
                        if eng.stop_event.is_set():
                            return False
                        try:
                            imgs = lf.locator("img")
                            for i in range(await imgs.count()):
                                el = imgs.nth(i)
                                try:
                                    if await el.is_visible():
                                        box = await el.bounding_box()
                                        if box and 15 <= box["width"] <= 280 and box["height"] >= 18:
                                            cap = el
                                            break
                                except Exception:
                                    pass
                        except Exception:
                            pass
                        if cap is not None:
                            break
                        await asyncio.sleep(0.4)
                    if cap is not None:
                        try:
                            ocr = _get_ocr()
                        except Exception as e:
                            eng.log("error", f"验证码识别组件加载失败：{_short(str(e), 80)}")
                            ocr = None
                        if ocr is not None:
                            for attempt in range(1, 9):
                                if eng.stop_event.is_set():
                                    return False
                                if attempt > 1:
                                    # 验证码刷新优先真实鼠标点击（JS click 在坊子等站点触发不了 Vue 刷新）
                                    await self._real_click_text(lf, "换一个")
                                    # 重新填一次账号密码，避免首次失败后表单被重置
                                    await self._eval(lf, JS_FILL_LOGIN, {"username": username, "password": password})
                                    await asyncio.sleep(0.9)
                                try:
                                    png = await self._captcha_png(cap)
                                    code = str(ocr.classification(png)).strip()
                                except Exception as e:
                                    eng.log("warn", f"读取验证码图片失败：{_short(str(e), 60)}")
                                    await asyncio.sleep(0.8)
                                    continue
                                eng.log("info", f"验证码识别结果：{code!r}（第 {attempt} 次）")
                                await self._eval(lf, JS_FILL_CAPTCHA, {"code": code})
                                await asyncio.sleep(0.25)
                                # 提交登录优先真实鼠标点击（部分站点 Vue 只响应真实点击）
                                await self._real_click_text(lf, "立即登录")
                                # 等待登录结果
                                ok = False
                                deadline = time.time() + 4.0
                                while time.time() < deadline:
                                    await asyncio.sleep(0.5)
                                    if await self._is_logged_in(eng, page) and not await self._login_frame_visible(eng, page):
                                        ok = True
                                        break
                                if ok:
                                    eng.log("success", "登录成功")
                                    await asyncio.sleep(1.0)
                                    await self._close_notices(eng, page)
                                    return True
                                # 未成功：若登录框已消失但仍未识别为登录，再确认一次
                                if not await self._login_frame_visible(eng, page):
                                    await asyncio.sleep(0.8)
                                    if await self._is_logged_in(eng, page):
                                        eng.log("success", "登录成功")
                                        return True
                                eng.log("warn", "本次登录未成功（可能验证码识别有误），重试…")
                            eng.log("error", "自动登录多次未成功，请在浏览器窗口中手动完成登录。")
                        else:
                            eng.log("warn", "缺少验证码识别组件，请手动登录。")
                    else:
                        eng.log("warn", "未找到验证码图片，请手动完成登录。")
                else:
                    eng.log("warn", "登录表单结构未识别，请手动完成登录。")
            else:
                eng.log("warn", "登录框未出现，请手动点击登录。")
        else:
            eng.log("warn", "未填写账号或密码，请在浏览器窗口中手动登录。")
            try:
                await page.evaluate(JS_CLICK_LOGIN_ENTRY)
            except Exception:
                pass

        # 手动登录等待（手动模式 / 自动登录失败 / 未填账号时都走这里）
        eng.log("warn", "等待手动登录：请在浏览器窗口中完成登录（自动登录未成功时也可在已打开的登录框里输入），成功后程序自动继续…")
        last = time.time()
        while not eng.stop_event.is_set():
            await asyncio.sleep(1.5)
            try:
                if await self._is_logged_in(eng, page) and not await self._login_frame_visible(eng, page):
                    eng.log("success", "登录成功，继续自动学习")
                    await asyncio.sleep(1.0)
                    await self._close_notices(eng, page)
                    return True
            except Exception:
                pass
            if time.time() - last > 25:
                last = time.time()
                eng.log("info", "仍在等待登录…（登录后自动继续）")
        return False

    # ---------------- 页面动作 ----------------
    async def _click_tab(self, lc, tab_text) -> bool:
        res = await self._eval(lc, JS_CLICK_BUTTON, {"texts": [tab_text]})
        return bool(res and res.get("clicked"))

    def _plan_center_tabs(self, raw_tabs, cur_year=None):
        """从页面识别到的标签中分离「年份筛选」与「培训班类型」：
        - 年份：优先选当前年（没有则选最大年份），只点这一个，避免在空年份间空等；
        - 类型：去掉年份/全部/更多等，保留专业课、公需课等，并合并配置兜底项。"""
        raw = [str(x).strip() for x in (raw_tabs or []) if str(x).strip()]
        years = [x for x in raw if re.fullmatch(r"20\d{2}\s*年?", x)]
        cy = str(cur_year or time.localtime().tm_year)
        target_year = None
        for cand in (cy, cy + "年"):
            if cand in years:
                target_year = cand
                break
        if target_year is None and years:
            target_year = sorted(years, key=lambda s: int(re.sub(r"\D", "", s) or 0))[-1]
        skip = set(years) | {"全部", "更多", "收起", "展开", "返回", "首页"}
        tabs = []
        for x in raw:
            if x in skip or x in tabs:
                continue
            tabs.append(x)
        for tt in self.cfg.get("center_tabs") or []:
            if tt not in tabs and tt not in skip:
                tabs.append(tt)
        return target_year, tabs

    async def _real_click_text(self, lf, text, timeout=2500) -> bool:
        """在登录框内点击指定文字：优先 Playwright 真实点击（触发 Vue 事件），失败退回 JS click。"""
        try:
            await lf.locator(f"text={text}").last.click(timeout=timeout)
            return True
        except Exception:
            pass
        res = await self._eval(lf, JS_CLICK_TEXT_EXACT, {"texts": [text]})
        return bool(res and res.get("clicked"))

    async def _captcha_png(self, cap):
        """把验证码图片转成白底放大 PNG 字节再交给 OCR。
        兼容 data:image/svg+xml 的 SVG 验证码（直接元素截图会得到空白图）与普通位图。"""
        try:
            data_url = await cap.evaluate(r"""async (img) => {
              if (!img.complete) { await new Promise(r => { img.onload = r; img.onerror = r; setTimeout(r, 1500); }); }
              const w = img.naturalWidth || img.width || 120;
              const h = img.naturalHeight || img.height || 40;
              const c = document.createElement('canvas');
              c.width = Math.max(160, w * 3); c.height = Math.max(60, h * 3);
              const g = c.getContext('2d');
              g.fillStyle = '#ffffff'; g.fillRect(0, 0, c.width, c.height);
              g.drawImage(img, 0, 0, c.width, c.height);
              return c.toDataURL('image/png');
            }""")
            if isinstance(data_url, str) and data_url.startswith("data:image/png;base64,"):
                png = base64.b64decode(data_url.split(",", 1)[1])
                if len(png) > 200:
                    return png
        except Exception:
            pass
        return await cap.screenshot()

    async def _parse_center(self, lc):
        arg = {"viewTexts": self.cfg["view_texts"], "selectTexts": self.cfg["select_texts"]}
        return await self._eval(lc, JS_CENTER_CARDS, arg, default=None) or {"cards": [], "tabs": []}

    async def _click_view_course(self, lc, title) -> bool:
        res = await self._eval(lc, JS_CLICK_VIEW, {"title": title, "viewTexts": self.cfg["view_texts"]})
        return bool(res and res.get("clicked"))

    # ---------------- 学习中心 ----------------
    async def step_center(self, eng, page):
        lc = await self._frame_with_text(eng, page, "learning/center", timeout=15, min_len=10)
        if lc is None:
            # 页面可能被路由回首页/未登录
            if not await self._is_logged_in(eng, page):
                return "relogin"
            # 重新导航到学习中心
            await self._goto_center(eng, page)
            lc = await self._frame_with_text(eng, page, "learning/center", timeout=15)
            if lc is None:
                return "waiting"
        await self._close_notices(eng, page)

        # 自动发现页面上的年份筛选与培训班类型标签（专业课 / 公需课 / 选修课…），识别不到用配置兜底
        base_info = await self._parse_center(lc)
        raw_tabs = [(t.get("t") or "").strip() for t in (base_info.get("tabs") or [])]
        target_year, tabs = self._plan_center_tabs(raw_tabs)
        if target_year:
            # 平台带年份筛选时优先切到当前年份（每年课程自动对应；历史年份如无课可学不逐个空点）
            await self._click_tab(lc, target_year)
            await asyncio.sleep(0.8)
            base_info = await self._parse_center(lc) or base_info

        summary_parts = []
        tabs_checked = 0
        has_selected = False
        all_selected_done = True
        incomplete_left = False
        prev_titles = None

        for tab in tabs:
            if eng.stop_event.is_set():
                return "stopped"
            await self._click_tab(lc, tab)
            # 等待内容刷新：轮询直到卡片出现且标题变化（或超时）
            cards = []
            deadline = time.time() + 6.0
            while time.time() < deadline:
                await asyncio.sleep(0.6)
                info = await self._parse_center(lc)
                cards = info.get("cards") or []
                if cards:
                    titles = tuple(c.get("title", "") for c in cards)
                    if prev_titles is None or titles != prev_titles:
                        break
            await asyncio.sleep(0.4)
            info = await self._parse_center(lc)
            cards = info.get("cards") or []
            tabs_checked += 1

            for c in cards:
                title = c.get("title") or ""
                pct = c.get("pct")
                pct_s = f"{pct}%" if pct is not None else "?"
                summary_parts.append(f"{tab[0:2]}·{_short(title, 22)} {pct_s}")
                if not c.get("hasView"):
                    # 未选课（开始选课）
                    continue
                has_selected = True
                self.saw_any_selected_training = True
                if title in self.completed_training_titles:
                    continue
                if pct is not None and pct >= 100:
                    continue
                if title in self.skipped_training_titles:
                    # 该培训班内有课时多次播放仍未标记完成，已放弃；不重复进入
                    incomplete_left = True
                    continue
                # 该培训班未完成：进入
                fails = self.view_click_fails.get(title, 0)
                if fails >= 3:
                    incomplete_left = True
                    continue
                ok = await self._click_view_course(lc, title)
                if ok:
                    eng.log("info", f"进入{tab}培训班：{_short(title, 32)}（学习进度 {pct_s}）")
                    self.pending_view_title = title
                    self.current_mycourse_title = title
                    if await self._wait_url(eng, page, "myCourse", 12):
                        mc = await self._frame_with_text(eng, page, "learning/myCourse", timeout=20)
                        if mc is not None:
                            return "acted"
                        return "relogin"
                    self.view_click_fails[title] = fails + 1
                    eng.log("warn", f"未能进入课程列表页，稍后重试（{fails + 1}/3）")
                    incomplete_left = True
                else:
                    self.view_click_fails[title] = fails + 1
                    incomplete_left = True
            prev_titles = tuple(c.get("title", "") for c in cards)

        summary = "；".join(summary_parts) if summary_parts else "未发现培训卡片"
        if summary != self.last_center_summary:
            self.last_center_summary = summary
            eng.log("info", f"学习中心概况：{summary}")

        if not has_selected:
            if not self.idle_logged:
                self.idle_logged = True
                eng.log("warn", "当前年度尚未选课（卡片显示「开始选课 / 开始报名」）。请先在网页中手动选好公需课/专业课，程序会自动开始学习。")
            return "waiting"

        if not incomplete_left and not self.saw_any_selected_training:
            return "waiting"

        if not incomplete_left and has_selected:
            eng.log("success", "所有已选培训班的学习进度均已达到 100%，学习任务已完成（考试请手动完成）。")
            return "complete"

        if not self.idle_logged:
            self.idle_logged = True
            if self.skipped_training_titles:
                eng.log("warn", f"有 {len(self.skipped_training_titles)} 个培训班未能全部完成（部分课时网站未记录进度），请手动检查；程序将保持等待。")
            else:
                eng.log("warn", "存在未完成培训班但暂未成功进入，稍后自动重试…")
        return "waiting"

    # ---------------- 我的课程 ----------------
    async def _parse_courses(self, mc):
        cards = await self._eval(mc, JS_COURSE_CARDS, default=None)
        return cards if isinstance(cards, list) else []

    async def step_my_course(self, eng, page):
        q = parse_qs(urlparse(page.url).query)
        tid = (q.get("tid") or [""])[0]
        if tid and tid in self.tid_done:
            await self._goto_center(eng, page)
            return "acted"

        mc = await self._frame_with_text(eng, page, "learning/myCourse", timeout=20, min_len=20)
        if mc is None:
            if not await self._is_logged_in(eng, page):
                return "relogin"
            await self._goto_center(eng, page)
            return "acted"
        await self._close_notices(eng, page)
        await asyncio.sleep(0.5)

        # 等卡片渲染
        cards = []
        deadline = time.time() + 12
        while time.time() < deadline:
            cards = await self._parse_courses(mc)
            if cards:
                break
            await asyncio.sleep(0.6)
        if not cards:
            tkey = self.current_mycourse_title or tid or "?"
            cnt = self.empty_mycourse_counts.get(tkey, 0) + 1
            self.empty_mycourse_counts[tkey] = cnt
            if cnt >= 2:
                self.skipped_training_titles.add(tkey)
                eng.log("warn", f"培训班「{_short(tkey, 24)}」未显示任何课程（可能尚未选课），已跳过；请手动检查该培训班")
            else:
                eng.log("warn", "培训课程列表为空或未加载出来，返回学习中心重试")
            await self._goto_center(eng, page)
            return "acted"

        local_done = self.local_done_courses
        not_done = [c for c in cards
                    if (c.get("pct") is None or c.get("pct", 0) < 100)
                    and _norm_title(c.get("title")) not in local_done]
        # 其中已放弃的课程（课时多次重播仍未被网站记录完成）不再重复进入
        unfinished = [c for c in not_done
                      if _norm_title(c.get("title")) not in self.skipped_course_titles]
        skipped_here = [c for c in not_done
                        if _norm_title(c.get("title")) in self.skipped_course_titles]
        extra = f"（其中 {len(skipped_here)} 门已跳过）" if skipped_here else ""
        eng.log("info", f"本培训班共 {len(cards)} 门课程，未完成 {len(not_done)} 门{extra}")

        if not unfinished:
            if skipped_here:
                # 仍有课程无法完成：绝不当作全部学完，也不标记该培训班完成
                eng.log("warn", f"本培训班仍有 {len(skipped_here)} 门课程未能全部学完（课时未被网站记录完成），先学其它培训班")
                if self.current_mycourse_title:
                    self.skipped_training_titles.add(self.current_mycourse_title)
                await asyncio.sleep(0.8)
                await self._goto_center(eng, page)
                return "acted"
            for c in cards:
                try:
                    eng.store.mark("course", f"course:{tid}:{c.get('title','')}", c.get("title", ""))
                except Exception:
                    pass
            if tid:
                self.tid_done.add(tid)
            if self.current_mycourse_title:
                self.completed_training_titles.add(self.current_mycourse_title)
            eng.log("success", f"本培训班全部课程已学完（{len(cards)} 门）")
            await asyncio.sleep(1.0)
            await self._goto_center(eng, page)
            return "acted"

        target = unfinished[0]
        title = target.get("title") or ""
        self.tried_courses.add(_norm_title(title))
        pct = target.get("pct")
        eng.log("info", f"进入课程：{_short(title, 40)}（学习进度 {pct if pct is not None else '?'}%）")
        res = await self._eval(mc, JS_CLICK_COURSE, {"title": title})
        if not res or not res.get("clicked"):
            eng.log("warn", "未能点击进入课程卡片，返回学习中心重试")
            await self._goto_center(eng, page)
            return "acted"
        if not await self._wait_url(eng, page, "/play", 15):
            eng.log("warn", "点击课程后页面未跳转到播放页，返回学习中心重试")
            await self._goto_center(eng, page)
            return "acted"
        pf = await self._frame_with_text(eng, page, "learning/play", timeout=25, min_len=10)
        if pf is None:
            if not await self._is_logged_in(eng, page):
                return "relogin"
            await asyncio.sleep(1.5)
        return "acted"

    # ---------------- 播放页 ----------------
    async def _parse_lessons(self, pf):
        lessons = await self._eval(pf, JS_LESSONS, default=None)
        return lessons if isinstance(lessons, list) else []

    async def _vstate(self, pf):
        return await self._eval(pf, JS_VIDEO_STATE, default={"exists": False})

    async def _vctrl(self, pf, op="play", speed=1.0, mute=True):
        return await self._eval(pf, JS_VIDEO_CTRL, {"op": op, "speed": speed, "mute": mute})

    async def _click_video_center(self, page, pf):
        try:
            box = await pf.locator("video").first.bounding_box()
            if box:
                await page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                return True
        except Exception:
            pass
        return False

    async def _start_video(self, eng, page, pf, speed, mute):
        await self._vctrl(pf, "play", speed, mute)
        await asyncio.sleep(0.5)
        st = await self._vstate(pf)
        if not st or not st.get("exists"):
            return
        if st.get("paused") and not st.get("ended"):
            # 真实鼠标点击播放区（提供用户手势，兼容阿里云播放器大播放按钮）
            await self._click_video_center(page, pf)
            await asyncio.sleep(0.5)
            await self._vctrl(pf, "play", speed, mute)
            await asyncio.sleep(0.4)
            st = await self._vstate(pf)
            if st.get("paused"):
                await self._click_video_center(page, pf)
                await asyncio.sleep(0.3)
                await self._vctrl(pf, "play", speed, mute)

    async def _wait_play_ready(self, eng, pf, timeout=25.0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            if eng.stop_event.is_set():
                return False
            lessons = await self._parse_lessons(pf)
            st = await self._vstate(pf)
            if lessons or (st and st.get("exists")):
                return True
            await asyncio.sleep(0.6)
        return False

    async def _wait_video_ready(self, eng, pf, timeout=25.0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            if eng.stop_event.is_set():
                return None
            st = await self._vstate(pf)
            if st and st.get("exists") and st.get("d", 0) > 0:
                return st
            # 尝试主动播放以触发加载
            await self._vctrl(pf, "play", 1.0 if self.rate_locked else float(eng.settings.get("playback_rate", 1.0) or 1.0),
                              bool(eng.settings.get("mute", True)))
            await asyncio.sleep(0.8)
        return None

    async def _wait_lesson_finished(self, eng, pf, lesson, timeout=22.0):
        """视频播完后等待网站把课时标记为已学完。"""
        deadline = time.time() + timeout
        last_confirm = 0
        while time.time() < deadline:
            if eng.stop_event.is_set():
                return False
            lessons = await self._parse_lessons(pf)
            cur = next((l for l in lessons if l.get("id") == lesson.get("id")), None)
            if cur and cur.get("finished"):
                return True
            # 自动切到了下一课时且原课时已完成
            if lessons and not any(l.get("id") == lesson.get("id") for l in lessons):
                return True
            if time.time() - last_confirm > 4:
                last_confirm = time.time()
                # 可能弹出「学完提示 / 继续学习」确认框
                await self._click_confirm_dialog(eng, pf)
            await asyncio.sleep(1.0)
        return False

    async def _click_confirm_dialog(self, eng, pf):
        try:
            res = await pf.evaluate(r"""() => {
              const vis = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.display !== 'none'; };
              for (const dlg of document.querySelectorAll('.el-dialog, .el-message-box, .modal, [role=dialog], .van-popup, .layui-layer')) {
                if (!vis(dlg)) continue;
                for (const b of dlg.querySelectorAll('button, span')) {
                  if (!vis(b)) continue;
                  const t = (b.innerText || '').trim();
                  if (['确定', '知道了', '我知道了', '继续学习', '下一节', '关闭'].includes(t)) {
                    (b.closest('button') || b).click();
                    return {clicked: true, text: t};
                  }
                }
              }
              return {clicked: false};
            }""")
            if res and res.get("clicked"):
                eng.log("info", f"处理弹窗：点击「{res.get('text')}」")
                await asyncio.sleep(0.6)
        except Exception:
            pass

    def _reload_or_skip(self, eng, lesson, reason):
        """同一课时刷新重试次数过多则跳过，避免无限刷新死循环。"""
        key = lesson.get("id") or lesson.get("text", "")
        n = self.lesson_reloads.get(key, 0) + 1
        self.lesson_reloads[key] = n
        if n > 5:
            eng.log("error", f"课时多次重试仍无法完成（{reason}），已跳过（请手动检查该课时）。")
            self.skipped_lessons.add(key)
            eng._set_status("运行中")
            return "acted"
        eng.log("warn", f"{reason}，刷新页面重试（第 {n}/5 次）")
        return "reload"

    async def _fast_finish(self, eng, page, pf, lesson, timeout=22.0):
        """极速模式：直接跳到视频结尾（FAST_TAIL_SECONDS=0 时 currentTime=duration）
        触发 ended 与平台上报，再等网站把课时标记为「已学完」。

        返回值：
        - True：网站已标记该课时学完；
        - "tail"：平台把进度限制到了末尾前约 2 分钟（实测 wfgyxx 会把进入最后 120 秒的
          跳转拉回到 时长-120s），此时视频正在正常播放，交给调用方按正常观看播完最后一段；
        - False：失败/未被记录，由调用方回退原速完整播放。
        """
        st = await self._vstate(pf)
        if not st or not st.get("exists"):
            return False
        try:
            d = float(st.get("d") or 0)
        except Exception:
            d = 0.0
        if d <= FAST_TAIL_SECONDS + 1:
            return False

        deadline = time.time() + timeout
        attempts = 0
        last_t = -1.0
        last_change = time.time()
        target_t = d - FAST_TAIL_SECONDS

        async def seek_tail():
            nonlocal attempts
            attempts += 1
            await self._eval(pf, JS_SEEK_END, {"offset": FAST_TAIL_SECONDS})
            await asyncio.sleep(0.5)
            s2 = await self._vstate(pf)
            if s2 and s2.get("exists") and s2.get("paused") and not s2.get("ended"):
                # 播放器可能因缺少用户手势停住：点一下画面再跳到末尾前 3 秒
                await self._click_video_center(page, pf)
                await asyncio.sleep(0.3)
                await self._eval(pf, JS_SEEK_END, {"offset": FAST_TAIL_SECONDS})

        await seek_tail()
        last_change = time.time()

        while time.time() < deadline:
            if eng.stop_event.is_set():
                return False
            st = await self._vstate(pf)
            if not st or not st.get("exists"):
                return False
            dd = float(st.get("d") or 0)
            tt = float(st.get("t") or 0)
            paused = bool(st.get("paused"))
            at_end = bool(st.get("ended")) or (dd > 0 and tt >= dd - 0.9)
            if at_end:
                # 已播到结尾：等网站更新课时状态（内部每秒轮询课时列表并处理确认弹窗）
                remain = min(15.0, max(4.0, deadline - time.time()))
                return await self._wait_lesson_finished(eng, pf, lesson, timeout=remain)

            # 被平台限制到最后约 2 分钟且在正常播放：不再反复跳，交给正常观看播完最后一段
            if (not paused) and dd > 0 and (dd - 130.0) <= tt <= (target_t - 1.0):
                eng.log("info", f"平台把进度限制在末尾前约 {int(dd - tt)} 秒，从该处继续正常播完最后一段")
                return "tail"

            now = time.time()
            if tt > last_t + 0.05:
                last_t = tt
                last_change = now
            # 只剩约 3 秒在正常播放时不打扰；仅当进度被风控拉回远处或停住不动才再跳一次
            pulled_back = dd > 0 and tt < dd - FAST_TAIL_SECONDS - 3.0
            stalled = (now - last_change) > 2.5 and not paused
            if pulled_back or stalled:
                if attempts >= 3:
                    return False
                await seek_tail()
                last_t = -1.0
                last_change = time.time()
            await asyncio.sleep(0.5)
        return False

    async def _watch_video(self, eng, page, pf, lesson):
        speed = float(eng.settings.get("playback_rate", 1.0) or 1.0)
        mute = bool(eng.settings.get("mute", True))
        ratio_need = min(0.995, max(0.5, float(eng.settings.get("watch_ratio", 0.95) or 0.95)))

        eng._set_status("学习中 · 视频播放中")
        await self._start_video(eng, page, pf, 1.0 if self.rate_locked else speed, mute)

        last_t = -1.0
        last_change = time.time()
        last_keep = 0.0
        last_log = 0.0
        last_pct_logged = -100
        last_paused_by_ui = False
        last_pause_note = 0.0
        last_lesson_check = 0.0
        stall_retries = 0

        while not eng.stop_event.is_set():
            if eng.pause_event.is_set():
                if not last_paused_by_ui:
                    await self._vctrl(pf, "pause")
                    last_paused_by_ui = True
                    eng._set_status("已暂停")
                await asyncio.sleep(0.3)
                continue
            elif last_paused_by_ui:
                last_paused_by_ui = False
                eng._set_status("运行中")
                await self._vctrl(pf, "play", 1.0 if self.rate_locked else speed, mute)

            st = await self._vstate(pf)
            now = time.time()
            eff_speed = 1.0 if self.rate_locked else speed

            if not st or not st.get("exists"):
                await asyncio.sleep(1.0)
                st2 = await self._vstate(pf)
                if st2 and st2.get("exists"):
                    continue
                # 视频消失：可能自动切换了课时或已学完
                lessons = await self._parse_lessons(pf)
                cur = next((l for l in lessons if l.get("id") == lesson.get("id")), None)
                if cur and cur.get("finished"):
                    eng.log("success", f"课时已完成：{_short(lesson.get('text'), 40)}")
                    self.lesson_reloads.pop(lesson.get("id") or lesson.get("text", ""), None)
                    return "acted"
                if lessons and not cur:
                    eng.log("info", "播放器已切换到其它课时")
                    return "acted"
                await asyncio.sleep(1.2)
                st3 = await self._vstate(pf)
                if not st3 or not st3.get("exists"):
                    stall_retries += 1
                    if stall_retries >= 3:
                        return self._reload_or_skip(eng, lesson, "视频元素消失")
                continue

            d = float(st.get("d") or 0)
            t = float(st.get("t") or 0)
            ended = bool(st.get("ended"))
            paused = bool(st.get("paused"))
            pct = int(t / d * 100) if d > 0 else 0
            pct = min(100, max(0, pct))

            # 检测平台是否锁定倍速（平台通常会在播放几秒内把 playbackRate 强制重置回 1.0）
            # 每轮都检查实际倍速，发现被重置立即锁定为 1.0×，之后不再强行改倍速，避免触发风控
            if speed > 1.02 and not self.rate_locked:
                try:
                    cur_rate = float(st.get("rate") or 1.0)
                except Exception:
                    cur_rate = 1.0
                if abs(cur_rate - speed) > 0.05:
                    self.rate_locked = True
                    eff_speed = 1.0
                    eng.log("warn", "该平台已锁定 1.0× 正常倍速，将按原速完整播放（已忽略倍速设置）。")
                    await self._vctrl(pf, "noop", 1.0, mute)

            # 每 5 秒检查课时状态（识别自动切换/已完成）
            if now - last_lesson_check >= 5.0:
                last_lesson_check = now
                lessons = await self._parse_lessons(pf)
                cur = next((l for l in lessons if l.get("id") == lesson.get("id")), None)
                if cur and cur.get("finished") and not lesson.get("finished"):
                    eng.log("success", f"课时已完成：{_short(lesson.get('text'), 40)}")
                    self.lesson_reloads.pop(lesson.get("id") or lesson.get("text", ""), None)
                    return "acted"
                active = next((l for l in lessons if l.get("active")), None)
                if active and active.get("id") != lesson.get("id") and not ended:
                    eng.log("info", f"播放器已切换到下一课时：{_short(active.get('text'), 36)}")
                    return "acted"

            # 播放结束：ended，或已到末尾阈值
            near_end = d > 0 and (ended or t >= d - 0.35 or (t / d) >= ratio_need and t >= d - 3)
            if ended or near_end:
                eng.log("success", f"视频播放结束：{_short(lesson.get('text'), 40)}（{_fmt(t)} / {_fmt(d)}）")
                eng._set_status("学习中 · 等待网站记录进度…")
                # 先确保视频真正播放到末尾（触发 ended 事件）
                if not ended and d > 0 and t < d - 0.2:
                    await self._vctrl(pf, "play", eff_speed, mute)
                    await asyncio.sleep(0.8)
                finished = await self._wait_lesson_finished(eng, pf, lesson, timeout=20)
                if finished:
                    eng.log("success", f"课时已标记完成：{_short(lesson.get('text'), 40)}")
                    eng._set_status("运行中")
                    self.lesson_reloads.pop(lesson.get("id") or lesson.get("text", ""), None)
                    self.lesson_retries.pop(lesson.get("id") or lesson.get("text", ""), None)
                    return "acted"
                if eng.stop_event.is_set():
                    return "stopped"
                # 网站未标记完成
                key = lesson.get("id") or lesson.get("text", "")
                cnt = self.lesson_retries.get(key, 0) + 1
                self.lesson_retries[key] = cnt
                if cnt <= 2:
                    return self._reload_or_skip(eng, lesson, f"视频已播完但网站尚未标记完成（第 {cnt}/2 次）")
                eng.log("error", "该课时多次播放后仍未标记为已学完，已跳过（请检查平台是否限制倍速/挂机）。")
                self.skipped_lessons.add(key)
                eng._set_status("运行中")
                return "acted"

            # 进度日志
            if pct >= last_pct_logged + 10 or now - last_log >= 30 or last_pct_logged < 0:
                last_pct_logged = pct
                last_log = now
                eng.log("info", f"视频进度 {pct}%（{_fmt(t)} / {_fmt(d) if d > 0 else '?'}）")
                eng._set_status(f"学习中 · 视频 {pct}%")

            # 进度是否前进
            if t > last_t + 0.02:
                last_t = t
                last_change = now
                stall_retries = 0

            # 保活：维持静音与倍速（平台锁速后保持 1.0×，不再强行改倍速）
            if now - last_keep >= 4.0:
                last_keep = now
                await self._vctrl(pf, "play" if paused and not ended else "noop", eff_speed, mute)
                st_after = await self._vstate(pf)
                if st_after and st_after.get("exists") and st_after.get("paused") and not st_after.get("ended"):
                    if now - last_pause_note >= 3.0:
                        if last_pause_note > 0:
                            eng.log("info", "检测到视频暂停，自动恢复播放…")
                        last_pause_note = now
                        await self._vctrl(pf, "play", eff_speed, mute)
                        await self._click_video_center(page, pf)
                        await asyncio.sleep(0.3)
                        await self._vctrl(pf, "play", eff_speed, mute)
            elif paused and now - last_pause_note >= 3.0:
                if last_pause_note > 0:
                    eng.log("info", "检测到视频暂停，自动恢复播放…")
                last_pause_note = now
                await self._vctrl(pf, "play", eff_speed, mute)
                await self._click_video_center(page, pf)

            # 卡住检测
            stalled = now - last_change
            if not paused and stalled > 25 and (now - last_pause_note >= 8):
                last_pause_note = now
                stall_retries += 1
                eng.log("info", f"视频缓冲/卡顿中（已停 {int(stalled)} 秒），尝试继续播放…")
                await self._vctrl(pf, "play", eff_speed, mute)
            if stalled > 150:
                return self._reload_or_skip(eng, lesson, "视频长时间无进度")

            await eng._sleep(1.0)
        return "stopped"

    async def step_play(self, eng, page):
        q = parse_qs(urlparse(page.url).query)
        tid = (q.get("tid") or [""])[0]
        cid = (q.get("cid") or [""])[0]

        pf = await self._frame_with_text(eng, page, "learning/play", timeout=25, min_len=10)
        if pf is None:
            if not await self._is_logged_in(eng, page):
                return "relogin"
            eng.log("warn", "播放页加载失败，刷新重试")
            await eng._reload_page()
            return "acted"
        await self._close_notices(eng, page)

        if not await self._wait_play_ready(eng, pf, timeout=25):
            eng.log("warn", "播放页内容加载超时，刷新重试")
            await eng._reload_page()
            return "acted"

        lessons = await self._parse_lessons(pf)
        if not lessons:
            eng.log("warn", "未识别到课程列表，刷新重试")
            await eng._reload_page()
            return "acted"

        title = await self._eval(pf, JS_PLAY_TITLE, default="") or ""

        def _lkey(ls):
            return ls.get("id") or ls.get("text", "")

        not_finished = [l for l in lessons if not l.get("finished")]
        skipped_here = [l for l in not_finished if _lkey(l) in self.skipped_lessons]
        unfinished = [l for l in not_finished if _lkey(l) not in self.skipped_lessons]

        if not unfinished:
            if skipped_here:
                # 仍有课时未被网站记录完成：绝不标记课程完成（避免误报“全部学完”）
                eng.log("warn", f"本课程仍有 {len(skipped_here)} 个课时未学完（网站未记录进度），先跳过该课程，学习其它课程")
                if title:
                    self.skipped_course_titles.add(_norm_title(title))
                await asyncio.sleep(1.0)
                await self._goto_my_course(eng, page, tid)
                return "acted"
            eng.log("success", f"本课程全部课时已学完：{_short(title, 40)}")
            if cid:
                eng.store.mark("course", f"course:{tid}:{cid}", title)
            if title:
                self.local_done_courses.add(_norm_title(title))
            await asyncio.sleep(1.2)
            await self._goto_my_course(eng, page, tid)
            return "acted"

        target = unfinished[0]
        if not target.get("active"):
            eng.log("info", f"切换到未学课时：{_short(target.get('text'), 42)}")
            res = await self._eval(pf, JS_CLICK_LESSON, {"id": target.get("id")})
            if not res or not res.get("clicked"):
                eng.log("warn", "点击课时失败，刷新页面重试")
                await eng._reload_page()
                return "acted"
            await asyncio.sleep(1.0)
            # 点击后重新读取：等待目标课时真正变为当前播放项，避免继续播放旧课时的视频
            deadline = time.time() + 6.0
            cur = target
            while time.time() < deadline and not eng.stop_event.is_set():
                await asyncio.sleep(0.5)
                lessons2 = await self._parse_lessons(pf)
                cur = next((l for l in lessons2 if l.get("id") == target.get("id")), None)
                if cur is None:
                    break
                if cur.get("finished"):
                    eng.log("success", f"课时已完成：{_short(cur.get('text'), 42)}")
                    return "acted"
                if cur.get("active"):
                    break
            if cur is not None and not cur.get("active") and not cur.get("finished"):
                eng.log("warn", "切换课时未生效，刷新页面重试")
                await eng._reload_page()
                return "acted"

        st = await self._wait_video_ready(eng, pf, timeout=25)
        if st is None:
            eng.log("warn", "视频加载失败，刷新页面重试")
            await eng._reload_page()
            return "acted"

        eng.log("info", f"开始学习：{_short(title, 32)} / {_short(target.get('text'), 36)}")

        # 极速模式：直接拉到视频结尾；只有网站把课时标成「已学完」才采用，否则回退原速
        lkey = _lkey(target)
        if eng.settings.get("fast_finish", True) and lkey not in self.fast_tried:
            self.fast_tried.add(lkey)
            if FAST_TAIL_SECONDS > 0:
                eng.log("info", f"极速模式：跳到视频末尾前 {FAST_TAIL_SECONDS:g} 秒…")
            else:
                eng.log("info", "极速模式：直接拉到视频结尾…")
            eng._set_status("学习中 · 极速模式尝试中")
            fast_res = await self._fast_finish(eng, page, pf, target)
            if fast_res is True:
                eng.log("success", f"网站已标记该课时学完（极速模式）：{_short(target.get('text'), 40)}")
                eng._set_status("运行中")
                return "acted"
            if fast_res == "tail":
                # 平台把进度限制到了末尾前约 2 分钟：从当前进度继续正常播完最后一段
                eng._set_status("学习中 · 视频播放中")
                res = await self._watch_video(eng, page, pf, target)
                if res == "reload":
                    await eng._reload_page()
                    return "acted"
                return res
            if eng.stop_event.is_set():
                return "stopped"
            eng.log("warn", "极速模式未被网站记录（平台可能校验实际观看时长），回退正常播放（被锁速时按 1× 原速）")
            eng._set_status("运行中")
            await eng._reload_page()
            return "acted"

        res = await self._watch_video(eng, page, pf, target)
        if res == "reload":
            await eng._reload_page()
            return "acted"
        return res

    # ---------------- 主流程 ----------------
    async def run(self, eng):
        page = await eng._current_page()
        if page is None:
            return "error"
        await self._close_notices(eng, page)

        if eng.settings.get("fast_finish", True):
            await self._install_alook_route(eng)

        if not await self._ensure_login(eng, page):
            return "stopped"

        if "/studyCenter" not in (page.url or "") or "/studyCenter/" in (page.url or ""):
            await self._goto_center(eng, page)
        else:
            # 确保学习中心内容加载
            lc = await self._frame_with_text(eng, page, "learning/center", timeout=8, min_len=10)
            if lc is None:
                await self._goto_center(eng, page)

        idle = 0
        while not eng.stop_event.is_set():
            if eng.pause_event.is_set():
                await eng._wait_if_paused()
                continue
            page = await eng._current_page()
            if page is None:
                await asyncio.sleep(1.0)
                continue
            await self._close_notices(eng, page)
            url = page.url or ""
            try:
                if "/studyCenter/myCourse" in url:
                    res = await self.step_my_course(eng, page)
                elif "/studyCenter/play" in url:
                    res = await self.step_play(eng, page)
                else:
                    res = await self.step_center(eng, page)
            except Exception as e:
                eng.log("warn", f"步骤异常（自动重试）：{type(e).__name__}: {_short(str(e), 110)}")
                await eng._sleep(1.5)
                continue

            if res == "complete":
                await eng._finish_completed()
                return "completed"
            if res == "relogin":
                eng.log("warn", "登录状态可能已失效，准备重新登录…")
                try:
                    await page.goto(self.base + "/", wait_until="domcontentloaded", timeout=60000)
                    await asyncio.sleep(1.5)
                except Exception:
                    pass
                if not await self._ensure_login(eng, page):
                    return "stopped"
                await self._goto_center(eng, page)
                idle = 0
                continue
            if res == "stopped":
                return "stopped"
            if res == "acted":
                idle = 0
                continue
            idle += 1
            await eng._sleep(1.5)
        return "stopped"
