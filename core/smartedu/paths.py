# -*- coding: utf-8 -*-
"""路径管理：配置、缓存、日志、浏览器资料统一放在程序目录下的「数据」文件夹（便携）。"""
import os
import sys
from pathlib import Path

APP_DIR_NAME = "继续教育自动学习工具"

# 源码运行时的项目根目录
_SOURCE_ROOT = Path(__file__).resolve().parents[2]  # 统一工程根目录（core/smartedu/paths.py 的上两级）


def app_dir() -> Path:
    """exe 或脚本所在目录"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return _SOURCE_ROOT


def bundle_dir() -> Path:
    """内置资源所在目录（PyInstaller onefile 解包目录或源码目录）"""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base)
    return _SOURCE_ROOT


def data_dir() -> Path:
    """暑期研修数据放在 数据/暑期研修/ 下，与其它模块隔离（配置/缓存/进度/日志/浏览器资料）。"""
    primary = app_dir() / "数据" / "暑期研修"
    try:
        primary.mkdir(parents=True, exist_ok=True)
        probe = primary / ".write_test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return primary
    except Exception:
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / APP_DIR_NAME / "暑期研修"
        base.mkdir(parents=True, exist_ok=True)
        return base


def cache_dir() -> Path:
    d = data_dir() / "cache"
    d.mkdir(parents=True, exist_ok=True)
    return d


def logs_dir() -> Path:
    d = data_dir() / "日志"
    d.mkdir(parents=True, exist_ok=True)
    return d


def profile_dir() -> Path:
    d = data_dir() / "浏览器资料"
    d.mkdir(parents=True, exist_ok=True)
    return d
