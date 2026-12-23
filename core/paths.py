# -*- coding: utf-8 -*-
"""路径管理：配置、进度、浏览器资料都放在程序目录下的「数据」文件夹（便携）。"""
import os
import sys
from pathlib import Path

APP_DIR_NAME = "继续教育自动学习工具"

# 源码运行时的项目根目录（core/ 的上一级）
_SOURCE_ROOT = Path(__file__).resolve().parent.parent


def app_dir() -> Path:
    """exe 或脚本所在目录"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return _SOURCE_ROOT


def data_dir() -> Path:
    """可写数据目录：优先程序目录/数据，不可写时回退到 LOCALAPPDATA。"""
    primary = app_dir() / "数据"
    try:
        primary.mkdir(parents=True, exist_ok=True)
        probe = primary / ".write_test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return primary
    except Exception:
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / APP_DIR_NAME
        base.mkdir(parents=True, exist_ok=True)
        return base


def progress_dir() -> Path:
    d = data_dir() / "progress"
    d.mkdir(parents=True, exist_ok=True)
    return d


def profile_dir() -> Path:
    d = data_dir() / "browser_profile"
    d.mkdir(parents=True, exist_ok=True)
    return d
