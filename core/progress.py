# -*- coding: utf-8 -*-
"""学习进度持久化：按课程网址分文件保存，支持断点续跑与统计。"""
import hashlib
import json
import re
import threading
import time
from datetime import datetime, date

from . import paths

KINDS = ("video", "quiz", "reading", "checkin", "course")


def norm_signature(text: str, limit: int = 160) -> str:
    s = re.sub(r"\s+", " ", (text or "")).strip().lower()
    return s[:limit]


class ProgressStore:
    def __init__(self, url: str, title: str = ""):
        self.url = url or ""
        self.key = hashlib.md5(self.url.encode("utf-8")).hexdigest()[:12]
        self.path = paths.progress_dir() / f"progress_{self.key}.json"
        self._lock = threading.Lock()
        self.data = {
            "url": self.url,
            "title": title,
            "status": "idle",
            "started_at": "",
            "updated_at": "",
            "done": {k: {} for k in KINDS},
            "notes": "",
        }
        self._load()

    def _load(self):
        try:
            if self.path.exists():
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(raw, dict) and raw.get("url") == self.url:
                    self.data.update(raw)
                    for k in KINDS:
                        self.data.setdefault("done", {}).setdefault(k, {})
        except Exception:
            pass

    def _now(self):
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def set_status(self, status: str, **extra):
        with self._lock:
            self.data["status"] = status
            if not self.data.get("started_at"):
                self.data["started_at"] = self._now()
            for k, v in extra.items():
                if v is not None:
                    self.data[k] = v
            self._save_locked()

    def set_title(self, title: str):
        if not title:
            return
        with self._lock:
            self.data["title"] = title
            self._save_locked()

    def has(self, kind: str, sig: str) -> bool:
        with self._lock:
            return sig in self.data["done"].get(kind, {})

    def mark(self, kind: str, sig: str, label: str = "") -> bool:
        """标记完成；已存在则返回 False。"""
        with self._lock:
            bucket = self.data["done"].setdefault(kind, {})
            if sig in bucket:
                return False
            bucket[sig] = {"label": (label or "")[:120], "at": self._now()}
            self.data["updated_at"] = self._now()
            self._save_locked()
            return True

    def counts(self) -> dict:
        with self._lock:
            d = self.data["done"]
            return {k: len(d.get(k, {})) for k in KINDS}

    def checkin_today(self) -> bool:
        today = date.today().isoformat()
        with self._lock:
            for key, val in self.data["done"].get("checkin", {}).items():
                if key.startswith(today) or (isinstance(val, dict) and str(val.get("at", "")).startswith(today)):
                    return True
        return False

    def _save_locked(self):
        try:
            self.data["updated_at"] = self._now()
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(self.path)
        except Exception:
            pass
