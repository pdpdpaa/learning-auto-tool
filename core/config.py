# -*- coding: utf-8 -*-
"""软件配置读写（数据/config.json）。

统一工具含三个模块（界面「使用模块」下拉选择）：
- ylxue     公需课 / 专业课（昌邑 wfgyxx、坊子 fzqwdx 等 ylxue 插件平台）
- qlteacher 教师教育网（yxjc.qlteacher.com）
- smartedu  暑期研修（国家中小学智慧教育平台 basic.smartedu.cn/training/...）
界面已精简：不保存账号密码，不提供倍速 / 题库 / AI 等无效选项。
"""
import json
from pathlib import Path

from . import paths

DEFAULT_COURSE_URL = "http://www.wfgyxx.cn/"   # 默认：昌邑继续教育平台（公需课/专业课模块）
DEFAULT_QLTEACHER_URL = "https://yxjc.qlteacher.com/project/cz2026/lesson/learn"
DEFAULT_SMARTEDU_URL = "https://basic.smartedu.cn/training/2026jjsqpx"

# (模块键, 界面显示名)；顺序即下拉顺序
MODULES = [
    ("ylxue", "公需课 / 专业课（昌邑、坊子等）"),
    ("qlteacher", "教师教育网（qlteacher）"),
    ("smartedu", "暑期研修（国家中小学智慧教育平台）"),
]
MODULE_DEFAULT_URL = {
    "ylxue": DEFAULT_COURSE_URL,
    "qlteacher": DEFAULT_QLTEACHER_URL,
    "smartedu": DEFAULT_SMARTEDU_URL,
}


def module_keys():
    return [k for k, _ in MODULES]


def module_choices():
    return [label for _, label in MODULES]


def module_label(key):
    for k, label in MODULES:
        if k == key:
            return label
    return MODULES[0][1]


def module_key_from_label(label):
    for k, lab in MODULES:
        if lab == label:
            return k
    return MODULES[0][0]


def module_default_url(key):
    return MODULE_DEFAULT_URL.get(key, DEFAULT_COURSE_URL)


DEFAULT_SETTINGS = {
    "module": "ylxue",               # 使用模块：ylxue / qlteacher / smartedu
    "url_ylxue": DEFAULT_COURSE_URL,
    "url_qlteacher": DEFAULT_QLTEACHER_URL,
    "url_smartedu": DEFAULT_SMARTEDU_URL,
    "course_url": DEFAULT_COURSE_URL,   # 当前模块正在使用的网址（内部同步）
    "browser": "自动选择",          # 内部固定自动选择系统 Edge / Chrome
    "login_mode": "手动登录（推荐·最通用）",  # 固定手动登录
    "playback_rate": 1.0,           # 固定 1× 原速（ylxue 平台锁倍速）
    "mute": True,                   # 静音播放
    "auto_quiz": False,             # 通用平台不自动做章节测验
    "fast_finish": True,            # ylxue 学习模式：True=极速（直接拉到视频结尾），False=正常（按时间原速）
    "buffer": 0.10,                 # 暑期研修：目标学时安全余量（学时）
    "save_log": True,               # 运行日志写入 数据/logs/学习日志_*.txt
    "reading_dwell": 3.0,           # 通用平台阅读每屏停留秒数（内部默认）
    "watch_ratio": 0.95,            # 通用平台视频看到多少比例算完成（内部默认）
    "ql_monitor": True,             # 教师教育网：全部学完后自动监测新课程
    "ql_monitor_interval": 600,     # 教师教育网：监测间隔（秒），0=关闭
    "ql_exam_mode": "auto",         # 教师教育网考试：auto 自动作答 / manual 人工完成
    "open_browser_headless": False, # 仅测试用
}

LOGIN_MODES = ["手动登录（推荐·最通用）"]
STUDY_MODES = ["极速模式（直接拉到视频结尾）", "正常模式（按时间原速看完）"]


def config_path():
    return paths.data_dir() / "config.json"


def _valid_url(u, default):
    s = str(u or "").strip()
    return s if s.lower().startswith(("http://", "https://")) else default


def load_settings() -> dict:
    data = dict(DEFAULT_SETTINGS)
    p = config_path()
    if p.exists():
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for k, v in raw.items():
                    if k in data:
                        data[k] = v
        except Exception:
            pass
    # 固定项以代码为准（老配置文件里的倍速/自动登录等一律不再生效）
    data["login_mode"] = LOGIN_MODES[0]
    data["browser"] = "自动选择"
    data["playback_rate"] = 1.0
    data["auto_quiz"] = False
    # 模块与各模块网址
    if data.get("module") not in MODULE_DEFAULT_URL:
        data["module"] = MODULES[0][0]
    for key, default in MODULE_DEFAULT_URL.items():
        data["url_" + key] = _valid_url(data.get("url_" + key), default)
    # 兼容旧配置：只有 course_url 时归到当前模块
    mod = data["module"]
    if not str(data.get("url_" + mod) or "").strip():
        data["url_" + mod] = _valid_url(data.get("course_url"), MODULE_DEFAULT_URL[mod])
    data["course_url"] = data["url_" + mod]
    # 类型归一化
    try:
        data["buffer"] = min(1.0, max(0.0, float(data.get("buffer") if data.get("buffer") is not None else 0.10)))
    except Exception:
        data["buffer"] = 0.10
    try:
        data["reading_dwell"] = float(data.get("reading_dwell") or 3.0)
    except Exception:
        data["reading_dwell"] = 3.0
    try:
        data["watch_ratio"] = float(data.get("watch_ratio") or 0.95)
    except Exception:
        data["watch_ratio"] = 0.95
    try:
        data["ql_monitor_interval"] = int(float(
            data.get("ql_monitor_interval", 600) if data.get("ql_monitor_interval") is not None else 600))
    except Exception:
        data["ql_monitor_interval"] = 600
    em = str(data.get("ql_exam_mode") or "auto").lower()
    data["ql_exam_mode"] = em if em in ("auto", "manual") else "auto"
    data["fast_finish"] = bool(data.get("fast_finish", True))
    data["mute"] = bool(data.get("mute", True))
    return data


def save_settings(settings: dict) -> None:
    p = config_path()
    data = dict(DEFAULT_SETTINGS)
    for k in data:
        if k in settings:
            data[k] = settings[k]
    mod = data.get("module") if data.get("module") in MODULE_DEFAULT_URL else MODULES[0][0]
    data["module"] = mod
    for key, default in MODULE_DEFAULT_URL.items():
        data["url_" + key] = _valid_url(data.get("url_" + key), default)
    data["course_url"] = data["url_" + mod]
    # 账号密码等隐私字段不落盘
    data.pop("username", None)
    data.pop("password", None)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def bank_path(settings: dict):
    """返回题库文件路径；未配置时使用 数据/题库.json"""
    p = (settings.get("bank_file") or "").strip()
    if p:
        return Path(p)
    return paths.data_dir() / "题库.json"


def ensure_bank_file(settings: dict):
    """确保题库文件存在，不存在则创建带示例的模板。"""
    p = bank_path(settings)
    if not p.exists():
        try:
            p.parent.mkdir(parents=True, exist_ok=True)
            sample = {
                "_说明": "题库格式：questions 为题目列表；answer 可填选项字母（如 \"A\" 或 [\"A\",\"C\"]），也可直接填选项文字。",
                "questions": [
                    {"question": "示例：中国特色社会主义最本质的特征是什么？", "answer": "A"},
                    {"question": "示例（多选）：下列属于继续教育学习形式的有哪些？", "answer": ["A", "B", "C"]},
                ],
            }
            p.write_text(json.dumps(sample, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass
    return p
