"""继续教育自动学习工具 —— 统一桌面端 GUI（customtkinter，仅供学习交流，不得以营利为目的）

三个模块合在一个界面里，顶部「使用模块」下拉选择，不同模块调用不同引擎：
- 公需课 / 专业课（ylxue 插件平台：昌邑 wfgyxx、坊子 fzqwdx 等）→ LearningEngine + YlxueSite（极速 / 正常模式）
- 教师教育网（qlteacher：yxjc.qlteacher.com）→ LearningEngine + QlteacherSite（监测新课、考试处理）
- 暑期研修（国家中小学智慧教育平台 basic.smartedu.cn/training/...）→ core.smartedu.StudyEngine（按学时缺口学习）
所有模块都是手动登录（程序只检测登录态），运行日志自动写入 数据/logs/。
"""
import asyncio
import os
import queue
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk

from core import APP_DISCLAIMER, APP_TITLE, __version__, config, paths, rules as rules_mod
from core.engine import LearningEngine
from core.smartedu import discover as sm_discover
from core.smartedu import paths as sm_paths
from core.smartedu.engine import StudyEngine as SmStudyEngine

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

BG = "#0f141d"
CARD = "#182130"
CARD_2 = "#1e2a3c"
BORDER = "#263246"
TEXT = "#e5ecf5"
MUTED = "#93a4bb"
ACCENT = "#2f7cf6"
GREEN = "#16a34a"
RED = "#dc2626"
AMBER = "#d97706"

MONITOR_OPTIONS = ["5 分钟", "10 分钟", "30 分钟", "1 小时", "关闭"]
MONITOR_VALUES = {"5 分钟": 300, "10 分钟": 600, "30 分钟": 1800, "1 小时": 3600, "关闭": 0}
EXAM_OPTIONS = ["自动作答（推荐）", "人工完成（遇考试暂停）"]
EXAM_VALUES = {"自动作答（推荐）": "auto", "人工完成（遇考试暂停）": "manual"}
BUFFER_OPTIONS = ["0.00", "0.05", "0.10", "0.15", "0.20"]


def font(size, weight="normal"):
    return ctk.CTkFont(family="Microsoft YaHei UI", size=size, weight=weight)


class Card(ctk.CTkFrame):
    def __init__(self, master, title):
        super().__init__(master, fg_color=CARD, corner_radius=12, border_width=1, border_color=BORDER)
        self.grid_columnconfigure(0, weight=1)
        self.title_label = ctk.CTkLabel(self, text=title, font=font(14, "bold"), text_color=TEXT, anchor="w")
        self.title_label.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 6))


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"{APP_DISCLAIMER} · {APP_TITLE} v{__version__}")
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        win_w, win_h = min(1180, max(960, sw - 40)), min(820, max(620, sh - 116))
        self.geometry(f"{win_w}x{win_h}+{max(0, (sw - win_w) // 2)}+10")
        self.minsize(min(1040, win_w), min(720, win_h))
        self.configure(fg_color=BG)

        self.settings = config.load_settings()
        self.msg_q = queue.Queue()
        self.engine = None
        self.worker_thread = None
        self.running = False
        self.paused = False
        self._closing = False
        self._sm_result = None
        self._active_module = None
        self._stop_requested = False
        self._poll_after_id = None

        self._build_ui()
        self._apply_settings_to_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._poll_after_id = self.after(100, self._poll_queue)
        self._set_status("空闲")

    # ============================================================
    # UI
    # ============================================================
    def _build_ui(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # ---------- 顶部 ----------
        header = ctk.CTkFrame(self, fg_color=BG, height=74)
        header.grid(row=0, column=0, sticky="ew", padx=22, pady=(16, 8))
        header.grid_columnconfigure(1, weight=1)
        logo = ctk.CTkLabel(header, text="▶", width=46, height=46, corner_radius=12,
                            fg_color=ACCENT, text_color="#ffffff", font=font(20, "bold"))
        logo.grid(row=0, column=0, rowspan=2, padx=(0, 14), pady=4)
        ctk.CTkLabel(header, text=APP_DISCLAIMER, font=font(20, "bold"), text_color=TEXT, anchor="w")\
            .grid(row=0, column=1, sticky="w")
        ctk.CTkLabel(header, text=f"{APP_TITLE} · 公需课/专业课 / 教师教育网 / 暑期研修 · 手动登录 / 自动看课 / 不内置浏览器",
                     font=font(12), text_color=MUTED, anchor="w").grid(row=1, column=1, sticky="w")

        self.status_badge = ctk.CTkLabel(header, text="空闲", width=120, height=32, corner_radius=16,
                                         fg_color="#243044", text_color=TEXT, font=font(13, "bold"))
        self.status_badge.grid(row=0, column=2, rowspan=2, padx=(12, 0))

        # ---------- 主体 ----------
        body = ctk.CTkFrame(self, fg_color=BG)
        body.grid(row=1, column=0, sticky="nsew", padx=22, pady=(0, 18))
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=0, minsize=470)
        body.grid_columnconfigure(1, weight=1)

        # ===== 左：配置滚动区 =====
        left_wrap = ctk.CTkFrame(body, fg_color=BG, width=470)
        left_wrap.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        left_wrap.grid_rowconfigure(0, weight=1)
        left_wrap.grid_columnconfigure(0, weight=1)

        self.left = ctk.CTkScrollableFrame(left_wrap, fg_color=BG, corner_radius=0,
                                           scrollbar_button_color="#2b3a52", scrollbar_button_hover_color="#3b4f6e")
        self.left.grid(row=0, column=0, sticky="nsew")
        self.left.grid_columnconfigure(0, weight=1)
        self._build_left(self.left)

        # 左下操作按钮（固定）
        actions = ctk.CTkFrame(left_wrap, fg_color=BG)
        actions.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        actions.grid_columnconfigure(0, weight=1)
        actions.grid_columnconfigure(1, weight=0)
        actions.grid_columnconfigure(2, weight=0)

        self.btn_start = ctk.CTkButton(actions, text="▶  开始学习", height=46, corner_radius=10,
                                       font=font(15, "bold"), fg_color=GREEN, hover_color="#15803d",
                                       command=self.start_study)
        self.btn_start.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.btn_pause = ctk.CTkButton(actions, text="暂停", width=88, height=46, corner_radius=10,
                                       font=font(14, "bold"), fg_color="#334155", hover_color="#475569",
                                       state="disabled", command=self.toggle_pause)
        self.btn_pause.grid(row=0, column=1, padx=(0, 8))
        self.btn_stop = ctk.CTkButton(actions, text="停止", width=88, height=46, corner_radius=10,
                                      font=font(14, "bold"), fg_color="#7f1d1d", hover_color=RED,
                                      state="disabled", command=self.stop_study)
        self.btn_stop.grid(row=0, column=2)

        small = ctk.CTkFrame(left_wrap, fg_color=BG)
        small.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        for i in range(3):
            small.grid_columnconfigure(i, weight=1)
        self._small_btn(small, "保存配置", 0, self.save_config_clicked)
        self._small_btn(small, "打开数据目录", 1, self.open_data_dir)
        self._small_btn(small, "编辑站点规则", 2, self.edit_rules)

        # ===== 右：统计 + 日志 =====
        right = ctk.CTkFrame(body, fg_color=BG)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)

        stats = ctk.CTkFrame(right, fg_color=BG)
        stats.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        for i in range(4):
            stats.grid_columnconfigure(i, weight=1, uniform="stat")
        self.stat_cells = []   # [(标题Label, 数值Label), ...]
        self.stat_labels = {}
        for i, color in enumerate(["#38bdf8", "#a78bfa", "#34d399", "#fbbf24"]):
            f = ctk.CTkFrame(stats, fg_color=CARD, corner_radius=12, border_width=1, border_color=BORDER)
            f.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 10, 0))
            t = ctk.CTkLabel(f, text="—", font=font(11), text_color=MUTED, anchor="w")
            t.pack(anchor="w", padx=14, pady=(10, 0))
            v = ctk.CTkLabel(f, text="0", font=font(26, "bold"), text_color=color, anchor="w")
            v.pack(anchor="w", padx=14, pady=(0, 10))
            self.stat_cells.append((t, v))
        self._update_stat_tiles("ylxue")

        log_card = ctk.CTkFrame(right, fg_color=CARD, corner_radius=12, border_width=1, border_color=BORDER)
        log_card.grid(row=1, column=0, sticky="nsew")
        log_card.grid_rowconfigure(1, weight=1)
        log_card.grid_columnconfigure(0, weight=1)

        log_head = ctk.CTkFrame(log_card, fg_color="transparent")
        log_head.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 6))
        log_head.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(log_head, text="运行日志", font=font(14, "bold"), text_color=TEXT, anchor="w")\
            .grid(row=0, column=0, sticky="w")
        ctk.CTkButton(log_head, text="清空", width=62, height=26, corner_radius=8, font=font(12),
                      fg_color="#2a384e", hover_color="#3a4d6a", command=self.clear_log)\
            .grid(row=0, column=1, sticky="e")

        text_wrap = tk.Frame(log_card, bg="#0b1018", highlightthickness=1, highlightbackground=BORDER)
        text_wrap.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        text_wrap.grid_rowconfigure(0, weight=1)
        text_wrap.grid_columnconfigure(0, weight=1)
        self.log_text = tk.Text(text_wrap, bg="#0b1018", fg="#cbd5e1", insertbackground="#cbd5e1",
                                relief="flat", bd=0, wrap="word", font=("Consolas", 10),
                                padx=10, pady=8, state="disabled")
        self.log_text.grid(row=0, column=0, sticky="nsew")
        sb = tk.Scrollbar(text_wrap, command=self.log_text.yview, bg="#0b1018", troughcolor="#0b1018",
                          activebackground="#334155", bd=0, width=10)
        sb.grid(row=0, column=1, sticky="ns")
        self.log_text.configure(yscrollcommand=sb.set)
        self.log_text.tag_configure("time", foreground="#64748b")
        self.log_text.tag_configure("info", foreground="#cbd5e1")
        self.log_text.tag_configure("success", foreground="#4ade80")
        self.log_text.tag_configure("warn", foreground="#fbbf24")
        self.log_text.tag_configure("error", foreground="#f87171")

        self._append_log("info", f"欢迎使用 {APP_TITLE} v{__version__}（{APP_DISCLAIMER}）。确认网址后点「开始学习」→ 在弹出的浏览器里手动登录 → 自动进学习中心扫描并学习。")
        self._append_log("info", "三个模块已合并（在「使用模块」下拉选择）：公需课/专业课（ylxue 插件平台）、教师教育网（qlteacher）、暑期研修（国家中小学智慧教育平台）；其他平台自动走通用流程。")
        self._append_log("info", "程序不内置浏览器内核，复用本机 Chrome / Edge；运行日志自动保存到 数据/logs/学习日志_日期_时间.txt，规则可在 数据/rules.json 中调整。")

    def _small_btn(self, parent, text, col, cmd):
        b = ctk.CTkButton(parent, text=text, height=30, corner_radius=8, font=font(12),
                          fg_color="#243044", hover_color="#33455e", text_color="#cbd5e1", command=cmd)
        b.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 6, 0))

    def _section_label(self, parent, text):
        ctk.CTkLabel(parent, text=text, font=font(12), text_color=MUTED, anchor="w")\
            .grid(sticky="w", padx=16, pady=(4, 2))

    def _build_left(self, parent):
        # ---------- 学习任务 ----------
        c1 = Card(parent, "学习任务")
        c1.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        c1.grid_columnconfigure(0, weight=0)
        c1.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(c1, text="使用模块", font=font(12), text_color=TEXT, anchor="w")\
            .grid(row=1, column=0, sticky="w", padx=(16, 8), pady=6)
        self.opt_module = ctk.CTkOptionMenu(c1, values=config.module_choices(), height=34, corner_radius=8,
                                            font=font(12), fg_color=CARD_2, button_color="#2d4566",
                                            dropdown_fg_color=CARD_2, command=self._on_module_change)
        self.opt_module.grid(row=1, column=1, sticky="ew", padx=(0, 16), pady=6)

        self.url_label = ctk.CTkLabel(c1, text="课程 / 学习中心网址（可直接粘贴）", font=font(12), text_color=MUTED, anchor="w")
        self.url_label.grid(row=2, column=0, columnspan=2, sticky="w", padx=16, pady=(4, 2))
        url_row = ctk.CTkFrame(c1, fg_color="transparent")
        url_row.grid(row=3, column=0, columnspan=2, sticky="ew", padx=16, pady=(0, 8))
        url_row.grid_columnconfigure(0, weight=1)
        self.entry_url = ctk.CTkEntry(url_row, height=38, corner_radius=8, font=font(13),
                                      placeholder_text="粘贴课程 / 学习中心 / 专题网址")
        self.entry_url.grid(row=0, column=0, sticky="ew")
        self.btn_default_url = ctk.CTkButton(url_row, text="默认网址", width=78, height=38, corner_radius=8,
                                             font=font(12), fg_color="#243044", hover_color="#33455e",
                                             text_color="#cbd5e1", command=self.reset_default_url)
        self.btn_default_url.grid(row=0, column=1, padx=(6, 0))
        self.btn_detect = ctk.CTkButton(url_row, text="检测研修专题", width=96, height=38, corner_radius=8,
                                        font=font(12), fg_color="#243044", hover_color="#33455e",
                                        text_color="#cbd5e1", command=self.detect_summer_topic, state="disabled")
        self.btn_detect.grid(row=0, column=2, padx=(6, 0))

        self.url_hint = ctk.CTkLabel(c1, text="", font=font(11), text_color="#7b8ca4", justify="left",
                                     anchor="w", wraplength=412)
        self.url_hint.grid(row=4, column=0, columnspan=2, sticky="w", padx=16, pady=(2, 12))

        # ---------- 学习设置 ----------
        c2 = Card(parent, "学习设置")
        c2.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        c2.grid_columnconfigure(1, weight=1)

        # 学习模式仅「公需课 / 专业课」模块使用，其它模块自动隐藏
        self.mode_frame = ctk.CTkFrame(c2, fg_color="transparent")
        self.mode_frame.grid(row=1, column=0, columnspan=2, sticky="ew")
        self.mode_frame.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(self.mode_frame, text="学习模式", font=font(12), text_color=TEXT, anchor="w")\
            .grid(row=0, column=0, sticky="w", padx=(16, 8), pady=6)
        self.opt_mode = ctk.CTkOptionMenu(self.mode_frame, values=config.STUDY_MODES, height=34, corner_radius=8,
                                          font=font(12), fg_color=CARD_2, button_color="#2d4566",
                                          dropdown_fg_color=CARD_2)
        self.opt_mode.grid(row=0, column=1, sticky="ew", padx=(0, 16), pady=6)

        self.sw_mute = ctk.CTkSwitch(c2, text="静音播放（避免声音打扰，推荐）", font=font(12), text_color=TEXT,
                                     progress_color=ACCENT)
        self.sw_mute.grid(row=2, column=0, columnspan=2, sticky="w", padx=16, pady=(6, 4))

        ctk.CTkLabel(c2, text="监测新课（教师教育网）", font=font(12), text_color=TEXT, anchor="w")\
            .grid(row=3, column=0, sticky="w", padx=(16, 8), pady=6)
        self.opt_monitor = ctk.CTkOptionMenu(c2, values=MONITOR_OPTIONS, height=34, corner_radius=8,
                                             font=font(12), fg_color=CARD_2, button_color="#2d4566",
                                             dropdown_fg_color=CARD_2)
        self.opt_monitor.grid(row=3, column=1, sticky="ew", padx=(0, 16), pady=6)

        ctk.CTkLabel(c2, text="考试处理（教师教育网）", font=font(12), text_color=TEXT, anchor="w")\
            .grid(row=4, column=0, sticky="w", padx=(16, 8), pady=6)
        self.opt_exam = ctk.CTkOptionMenu(c2, values=EXAM_OPTIONS, height=34, corner_radius=8,
                                          font=font(12), fg_color=CARD_2, button_color="#2d4566",
                                          dropdown_fg_color=CARD_2)
        self.opt_exam.grid(row=4, column=1, sticky="ew", padx=(0, 16), pady=6)

        ctk.CTkLabel(c2, text="学时余量（暑期研修）", font=font(12), text_color=TEXT, anchor="w")\
            .grid(row=5, column=0, sticky="w", padx=(16, 8), pady=6)
        self.opt_buffer = ctk.CTkOptionMenu(c2, values=BUFFER_OPTIONS, height=34, corner_radius=8,
                                            font=font(12), fg_color=CARD_2, button_color="#2d4566",
                                            dropdown_fg_color=CARD_2)
        self.opt_buffer.grid(row=5, column=1, sticky="ew", padx=(0, 16), pady=6)

        ctk.CTkLabel(c2, text="按「使用模块」调用对应引擎：公需课/专业课→学习中心扫描课时（学习模式仅此模块显示：极速直达结尾 / 正常原速）；\n"
                              "教师教育网→我的课程接口驱动（监测新课、考试处理仅此模块生效）；\n"
                              "暑期研修→按学时缺口只播所需片段（学时余量=目标外多留的保险学时，默认 0.10）。\n"
                              "静音对所有模块生效；所有模块都在弹出的 Edge 里由你手动登录一次。",
                     font=font(11), text_color="#7b8ca4", justify="left", anchor="w", wraplength=412)\
            .grid(row=6, column=0, columnspan=2, sticky="w", padx=16, pady=(4, 12))

    # ============================================================
    # 配置 <-> UI
    # ============================================================
    def _current_module(self) -> str:
        return config.module_key_from_label(self.opt_module.get())

    STAT_DEFS = {
        "default": [("video", "已看课时"), ("quiz", "完成测验"), ("reading", "阅读文章"), ("checkin", "每日签到")],
        "smartedu": [("recognized", "已认定学时"), ("studied", "已学习学时"), ("cap", "总学时"), ("percent", "完成进度")],
    }

    def _update_stat_tiles(self, key: str):
        """统计卡片：暑期研修按学时缺口展示，公需课/专业课与教师教育网按通用计数展示。"""
        defs = self.STAT_DEFS["smartedu"] if key == "smartedu" else self.STAT_DEFS["default"]
        self.stat_labels = {}
        for (title_l, value_l), (k, title) in zip(self.stat_cells, defs):
            try:
                title_l.configure(text=title)
                value_l.configure(text="0")
            except Exception:
                pass
            self.stat_labels[k] = value_l

    def _update_module_ui(self, key: str):
        try:
            self._update_stat_tiles(key)
        except Exception:
            pass
        # 学习模式（极速 / 正常）只属于公需课/专业课（ylxue）模块，其它模块不显示该功能
        try:
            if key == "ylxue":
                self.mode_frame.grid()
            else:
                self.mode_frame.grid_remove()
        except Exception:
            pass
        if key == "qlteacher":
            self.url_label.configure(text="课程 / 学习中心网址（填教师教育网「我的课程」页完整网址，直接粘贴）")
            self.url_hint.configure(text="示例：https://yxjc.qlteacher.com/project/cz2026/lesson/learn（项目编号按当年地址栏复制，程序自动解析）。\n点「开始学习」后在弹出的浏览器里手动登录，登录后自动学习；监测新课 / 考试处理仅本模块生效。")
            self.btn_default_url.configure(text="默认网址")
            self.btn_detect.configure(state="disabled")
        elif key == "smartedu":
            self.url_label.configure(text="暑期研修专题网址（默认 2026 年专题，换年/换期粘贴新网址）")
            self.url_hint.configure(text="默认：https://basic.smartedu.cn/training/2026jjsqpx 。点「检测研修专题」可按年度规律探测最新专题并自动填入。\n点「开始学习」后在弹出的浏览器里手动登录（账号、密码、协议、滑块都由你操作），登录后按学时缺口自动学习。")
            self.btn_default_url.configure(text="默认网址")
            self.btn_detect.configure(state="normal")
        else:
            self.url_label.configure(text="课程 / 学习中心网址（默认昌邑，可改成自己地区的网址直接粘贴进来）")
            self.url_hint.configure(text="默认昌邑 http://www.wfgyxx.cn/（坊子 https://www.fzqwdx.net/）。无需填写账号密码：点「开始学习」后程序自动打开登录框，你在弹出的浏览器里登录一次即可；检测到登录成功后自动进入学习中心扫描并开始学习。")
            self.btn_default_url.configure(text="默认昌邑")
            self.btn_detect.configure(state="disabled")

    def _on_module_change(self, choice=None):
        old = getattr(self, "_active_module", None)
        cur_url = self.entry_url.get().strip()
        if old:
            self.settings["url_" + old] = cur_url
        new_key = self._current_module()
        self._active_module = new_key
        self.settings["module"] = new_key
        url = self.settings.get("url_" + new_key) or config.module_default_url(new_key)
        self.entry_url.delete(0, "end")
        self.entry_url.insert(0, url)
        self._update_module_ui(new_key)

    def _apply_settings_to_ui(self):
        s = self.settings
        mod = s.get("module") if s.get("module") in config.module_keys() else "ylxue"
        self._active_module = mod
        self.opt_module.set(config.module_label(mod))
        url = s.get("url_" + mod) or s.get("course_url") or config.module_default_url(mod)
        self.entry_url.insert(0, url)
        self._update_module_ui(mod)
        if s.get("mute", True):
            self.sw_mute.select()
        else:
            self.sw_mute.deselect()
        self.opt_mode.set(config.STUDY_MODES[0] if s.get("fast_finish", True) else config.STUDY_MODES[1])
        try:
            mi = int(s.get("ql_monitor_interval", 600))
        except Exception:
            mi = 600
        mi_text = next((k for k, v in MONITOR_VALUES.items() if int(v) == mi), "10 分钟")
        self.opt_monitor.set(mi_text)
        em = str(s.get("ql_exam_mode", "auto") or "auto").lower()
        em_text = next((k for k, v in EXAM_VALUES.items() if v == em), EXAM_OPTIONS[0])
        self.opt_exam.set(em_text)
        try:
            bv = float(s.get("buffer", 0.10))
        except Exception:
            bv = 0.10
        btxt = next((x for x in BUFFER_OPTIONS if abs(float(x) - bv) < 1e-6), "0.10")
        self.opt_buffer.set(btxt)

    def _collect_settings(self):
        s = dict(self.settings)
        mod = self._current_module()
        s["module"] = mod
        url = self.entry_url.get().strip()
        s["course_url"] = url
        s["url_" + mod] = url
        s["mute"] = bool(self.sw_mute.get())
        s["fast_finish"] = str(self.opt_mode.get()).startswith("极速")
        s["ql_monitor_interval"] = MONITOR_VALUES.get(self.opt_monitor.get(), 600)
        s["ql_monitor"] = int(s["ql_monitor_interval"]) > 0
        s["ql_exam_mode"] = EXAM_VALUES.get(self.opt_exam.get(), "auto")
        try:
            s["buffer"] = float(self.opt_buffer.get() or 0.10)
        except Exception:
            s["buffer"] = 0.10
        # 固定项：始终自动选浏览器、手动登录、1× 原速、不自动做题
        s["browser"] = "自动选择"
        s["login_mode"] = config.LOGIN_MODES[0]
        s["playback_rate"] = 1.0
        s["auto_quiz"] = False
        s["open_browser_headless"] = False
        return s

    # ============================================================
    # 操作
    # ============================================================
    def _prepare_run_ui(self, s, module_key):
        self.settings = s
        try:
            config.save_settings(s)
        except Exception:
            pass
        self._sm_result = None
        self._stop_requested = False
        self._reset_stats()
        self._set_status("运行中", "info")
        self.btn_start.configure(state="disabled", text="学习中…")
        self.btn_pause.configure(state="normal", text="暂停")
        self.btn_stop.configure(state="normal")
        self.running = True
        self.paused = False
        self._append_log("info", "────────── 开始学习 ──────────")
        self._append_log("info", f"使用模块：{config.module_label(module_key)}")
        self._append_log("info", f"目标网址：{s['course_url']}")

    def start_study(self):
        if self.running:
            return
        s = self._collect_settings()
        mod = s.get("module") or "ylxue"
        url = s["course_url"]
        if not url:
            messagebox.showwarning("缺少网址", "请先填写网址（公需课/专业课、教师教育网课程页或暑期研修专题页）。")
            return
        if not url.lower().startswith(("http://", "https://")):
            url = "https://" + url
            s["course_url"] = url
            self.entry_url.delete(0, "end")
            self.entry_url.insert(0, url)
        if mod == "smartedu":
            try:
                sm_discover.parse_train_url(url)
            except Exception as e:
                messagebox.showwarning("暑期研修专题网址不正确", str(e))
                return
            self._prepare_run_ui(s, mod)
            self._start_smartedu(s)
            return
        # 公需课/专业课（ylxue）或教师教育网（qlteacher）：LearningEngine 按模块调用专用适配
        self._prepare_run_ui(s, mod)
        engine = LearningEngine(
            s,
            rules=rules_mod.load_rules(),
            on_log=lambda lvl, msg: self.msg_q.put(("log", lvl, msg)),
            on_status=lambda text: self.msg_q.put(("status", text)),
            on_stats=lambda counts: self.msg_q.put(("stats", counts)),
        )
        self.engine = engine

        def worker():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(engine.run())
            except Exception as e:
                self.msg_q.put(("log", "error", f"引擎异常：{type(e).__name__}: {e}"))
                self.msg_q.put(("status", "出错"))
            finally:
                try:
                    loop.close()
                except Exception:
                    pass
                self.msg_q.put(("done",))

        self.worker_thread = threading.Thread(target=worker, daemon=True, name="LearningWorker")
        self.worker_thread.start()

    def _start_smartedu(self, s):
        """暑期研修模块：在后台线程运行 core.smartedu.StudyEngine（同步 Playwright）。"""
        def worker():
            try:
                log_path = str(sm_paths.logs_dir() / f"smartedu_{time.strftime('%Y%m%d_%H%M%S')}.log")
                put_log = lambda lvl, msg: self.msg_q.put(("log", lvl, msg))
                meta = sm_discover.resolve_meta(s["course_url"], log=put_log)
                if self._stop_requested:
                    return
                self.msg_q.put(("log", "info", f"暑期研修专题：{meta.train_title}（{meta.short_name}），{len(meta.modules)} 个模块 / 总学时 {meta.total_cap:g}"))
                sm_settings = {"browser": "自动选择", "buffer": float(s.get("buffer", 0.10)),
                               "mute": bool(s.get("mute", True)), "train_url": s["course_url"], "log_path": log_path}
                eng = SmStudyEngine(
                    sm_settings, meta,
                    on_log=put_log,
                    on_status=lambda text: self.msg_q.put(("status", text)),
                    on_progress=lambda snap: self.msg_q.put(("progress", snap)),
                    on_finished=lambda res: self.msg_q.put(("sm_result", res)),
                )
                self.engine = eng
                if self._stop_requested:
                    return
                eng.run()
            except Exception as e:
                self.msg_q.put(("log", "error", f"暑期研修运行异常：{type(e).__name__}: {e}"))
                self.msg_q.put(("status", "出错"))
            finally:
                self.msg_q.put(("done",))

        self.worker_thread = threading.Thread(target=worker, daemon=True, name="SmarteduWorker")
        self.worker_thread.start()

    def toggle_pause(self):
        if not self.running or self.engine is None:
            return
        self.paused = not self.paused
        self.engine.set_paused(self.paused)
        if self.paused:
            self.btn_pause.configure(text="继续")
            self._set_status("已暂停", "warn")
            self._append_log("warn", "已暂停（按「继续」恢复）")
        else:
            self.btn_pause.configure(text="暂停")
            self._set_status("运行中", "info")
            self._append_log("info", "继续学习")

    def stop_study(self):
        if not self.running:
            return
        self._stop_requested = True
        if self.engine is None:
            self.btn_stop.configure(state="disabled", text="停止中…")
            self._set_status("正在停止…", "warn")
            self._append_log("warn", "正在停止，请稍候…")
            return
        if self.paused:
            self.paused = False
            self.engine.set_paused(False)
            self.btn_pause.configure(text="暂停")
        self.engine.request_stop()
        self.btn_stop.configure(state="disabled", text="停止中…")
        self._set_status("正在停止…", "warn")
        self._append_log("warn", "正在停止，请稍候…")

    def reset_default_url(self):
        """一键恢复当前模块的默认网址（昌邑 / 教师教育网示例 / 研修专题）。"""
        key = self._current_module()
        self.entry_url.delete(0, "end")
        self.entry_url.insert(0, config.module_default_url(key))

    def detect_summer_topic(self):
        """暑期研修：按年度规律探测最新专题并填入网址框。"""
        if self.running:
            messagebox.showinfo("提示", "正在运行学习任务，请先停止后再检测最新专题。")
            return
        if self._current_module() != "smartedu":
            self.opt_module.set(config.module_label("smartedu"))
            self._on_module_change()
        self._append_log("info", "开始检测最新暑期研修专题（按年度规律探测并刷新课程/视频清单）…")

        def job():
            try:
                found = sm_discover.find_latest_training(log=lambda lvl, msg: self.msg_q.put(("log", lvl, msg)))
                if not found:
                    self.msg_q.put(("log", "warn", "未探测到可用专题，请把今年研修专题主页网址粘贴到网址框。"))
                    return
                url = found[0] if isinstance(found, (tuple, list)) else str(found)
                self.msg_q.put(("set_url", url, "smartedu"))
                self.msg_q.put(("log", "success", f"检测到最新专题：{url}"))
            except Exception as e:
                self.msg_q.put(("log", "error", f"检测最新专题失败：{type(e).__name__}: {e}"))

        threading.Thread(target=job, daemon=True, name="DetectWorker").start()

    def save_config_clicked(self):
        self.settings = self._collect_settings()
        try:
            config.save_settings(self.settings)
        except Exception as e:
            messagebox.showerror("保存失败", str(e))
            return
        self._append_log("success", "配置已保存")

    def open_data_dir(self):
        try:
            d = paths.data_dir()
            d.mkdir(parents=True, exist_ok=True)
            os.startfile(str(d))  # type: ignore[attr-defined]
        except Exception as e:
            messagebox.showerror("打开失败", str(e))

    def edit_rules(self):
        try:
            rules_mod.load_rules()  # 确保存在 rules.json
            os.startfile(str(rules_mod.rules_path()))  # type: ignore[attr-defined]
        except Exception as e:
            messagebox.showerror("打开失败", str(e))

    def clear_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    # ============================================================
    # 队列 / 状态刷新
    # ============================================================
    def _poll_queue(self):
        self._poll_after_id = None
        if self._closing:
            return
        try:
            for _ in range(120):
                item = self.msg_q.get_nowait()
                kind = item[0]
                if kind == "log":
                    self._append_log(item[1], item[2])
                elif kind == "status":
                    self._handle_status(item[1])
                elif kind == "stats":
                    self._update_stats(item[1])
                elif kind == "progress":
                    self._handle_progress(item[1])
                elif kind == "sm_result":
                    self._sm_result = item[1]
                elif kind == "set_url":
                    if item[1]:
                        self.entry_url.delete(0, "end")
                        self.entry_url.insert(0, item[1])
                elif kind == "done":
                    self._on_worker_done()
        except queue.Empty:
            pass
        except Exception:
            pass
        if not self._closing:
            try:
                self._poll_after_id = self.after(100, self._poll_queue)
            except Exception:
                self._poll_after_id = None

    def destroy(self):
        self._closing = True
        try:
            if self._poll_after_id is not None:
                self.after_cancel(self._poll_after_id)
        except Exception:
            pass
        self._poll_after_id = None
        super().destroy()

    def _handle_progress(self, snap):
        try:
            rec = float(getattr(snap, "overall_recognized", 0) or 0)
            cap = float(getattr(snap, "overall_cap", 0) or 0)
            studied = float(getattr(snap, "overall_studied", 0) or 0)
            self._set_status(f"学习中 · 已认定 {rec:.2f}/{cap:g} 学时", "info")
            vals = {
                "recognized": f"{rec:.2f}",
                "studied": f"{studied:.2f}",
                "cap": f"{cap:g}",
                "percent": f"{(rec / cap * 100 if cap > 0 else 0):.0f}%",
            }
            for k, text in vals.items():
                w = self.stat_labels.get(k)
                if w is not None:
                    w.configure(text=text)
        except Exception:
            pass

    def _handle_status(self, text):
        color = "info"
        if text in ("已完成",):
            color = "success"
        elif text.startswith(("等待", "已暂停", "正在停止", "部分完成")) or text == "等待中":
            color = "warn"
        elif text in ("出错",):
            color = "error"
        elif text in ("运行中",) or text.startswith("学习中"):
            color = "info"
        self._set_status(text, color)

    def _on_worker_done(self):
        self.running = False
        self.paused = False
        self.btn_start.configure(state="normal", text="▶  开始学习")
        self.btn_pause.configure(state="disabled", text="暂停")
        self.btn_stop.configure(state="disabled", text="停止")
        eng = self.engine
        if eng is not None and hasattr(eng, "store"):
            st = eng.store.data.get("status")
            if st == "completed":
                self._set_status("已完成", "success")
            elif st == "paused":
                self._set_status("已停止", "muted")
            elif st == "error":
                self._set_status("出错", "error")
        elif self._sm_result:
            res = self._sm_result
            if res == "completed":
                self._set_status("已完成", "success")
                self._append_log("success", "暑期研修学时已全部认定完成")
            elif res == "stopped":
                self._set_status("已停止", "muted")
            elif res == "partial":
                self._set_status("部分完成", "warn")
                self._append_log("warn", "部分模块未能自动完成，请查看日志")
            elif res == "error":
                self._set_status("出错", "error")
        elif self._stop_requested:
            self._set_status("已停止", "muted")
        self._append_log("info", "────────── 本次运行结束 ──────────")
        self.engine = None
        self._sm_result = None

    def _set_status(self, text, tone="muted"):
        colors = {
            "info": ("#1d4ed8", "#ffffff"),
            "success": ("#15803d", "#ffffff"),
            "warn": ("#b45309", "#ffffff"),
            "error": ("#b91c1c", "#ffffff"),
            "muted": ("#243044", "#cbd5e1"),
        }
        bg, fg = colors.get(tone, colors["muted"])
        try:
            self.status_badge.configure(text=text, fg_color=bg, text_color=fg)
        except Exception:
            pass

    def _append_log(self, level, msg):
        try:
            ts = time.strftime("%H:%M:%S")
            self.log_text.configure(state="normal")
            self.log_text.insert("end", f"[{ts}] ", "time")
            tag = level if level in ("info", "success", "warn", "error") else "info"
            prefix = {"info": "", "success": "✔ ", "warn": "⚠ ", "error": "✖ "}.get(tag, "")
            self.log_text.insert("end", prefix + str(msg) + "\n", tag)
            self.log_text.see("end")
            self.log_text.configure(state="disabled")
        except Exception:
            pass

    def _reset_stats(self):
        for v in self.stat_labels.values():
            try:
                v.configure(text="0")
            except Exception:
                pass

    def _update_stats(self, counts):
        for k, w in self.stat_labels.items():
            try:
                w.configure(text=str(int(counts.get(k, 0))))
            except Exception:
                pass

    def _on_close(self):
        if self._closing:
            return
        if self.running:
            if not messagebox.askyesno("退出确认", "学习任务正在运行，确定要停止并退出吗？"):
                return
            self._closing = True
            self._stop_requested = True
            self._append_log("warn", "正在停止任务并关闭自动化浏览器，请稍候…")
            try:
                self.update_idletasks()
            except Exception:
                pass
            try:
                if self.engine is not None:
                    self.engine.request_stop()
            except Exception:
                pass
            # 等后台线程完成浏览器清理，避免窗口关闭后残留自动化浏览器进程
            t = self.worker_thread
            deadline = time.time() + 20.0
            while t is not None and t.is_alive() and time.time() < deadline:
                try:
                    self.update()
                except Exception:
                    break
                t.join(timeout=0.1)
            try:
                from core.browser import close_browser_process
                eng = self.engine
                close_browser_process(getattr(eng, "_browser_info", None) if eng is not None else None)
            except Exception:
                pass
        else:
            try:
                if self.engine is not None:
                    self.engine.request_stop()
            except Exception:
                pass
        try:
            config.save_settings(self._collect_settings())
        except Exception:
            pass
        self._closing = True
        try:
            self.destroy()
        except Exception:
            pass


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
