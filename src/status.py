"""Periodic status so long waits never go silent."""

from __future__ import annotations

import threading
import time
from typing import Callable

INTERVAL = 30

_lock = threading.Lock()
_state = {"text": "运行中", "last_log": 0.0}
_stop = threading.Event()
_thread: threading.Thread | None = None
_emit: Callable[[str], None] | None = None


def format_duration(seconds: float) -> str:
    total = max(0, int(seconds))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}h{minutes:02d}m{secs:02d}s"
    if minutes:
        return f"{minutes}m{secs:02d}s"
    return f"{secs}s"


def mark_log() -> None:
    with _lock:
        _state["last_log"] = time.time()


def set_status(text: str) -> None:
    with _lock:
        _state["text"] = text or "运行中"


def current_status() -> str:
    with _lock:
        return str(_state["text"])


def sleep_with_status(seconds: float, status: str | None = None) -> None:
    """Sleep, and report remaining time at least every 30 seconds."""
    if status:
        set_status(status)
    remaining = max(0.0, float(seconds))
    deadline = time.time() + remaining
    next_report = time.time() + INTERVAL
    while True:
        left = deadline - time.time()
        if left <= 0:
            return
        if time.time() >= next_report:
            _say(f"{current_status()} · 剩余 {format_duration(left)}")
            next_report = time.time() + INTERVAL
        time.sleep(min(left, 1.0))
        mark_log()


def start(emit: Callable[[str], None]) -> None:
    global _thread, _emit
    stop()
    _emit = emit
    _stop.clear()
    mark_log()
    _thread = threading.Thread(target=_watch, name="status-pulse", daemon=True)
    _thread.start()


def stop() -> None:
    global _thread, _emit
    _stop.set()
    if _thread is not None and _thread.is_alive() and threading.current_thread() is not _thread:
        _thread.join(timeout=1)
    _thread = None
    _emit = None


def _say(message: str) -> None:
    mark_log()
    if _emit is not None:
        _emit(message)


def _watch() -> None:
    while not _stop.wait(1):
        with _lock:
            silent = time.time() - _state["last_log"]
            text = _state["text"]
        if silent >= INTERVAL:
            _say(f"{text} · 仍在运行")
