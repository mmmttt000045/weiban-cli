"""Load optional config.toml and merge it with command-line flags."""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

from .paths import RUNTIME_DIR

CONFIG_NAME = "config.toml"
EXAMPLE_NAME = "config.example.toml"

DEFAULTS: dict[str, Any] = {
    "study_mode": "true",
    "exam_mode": "false",
    "random_answer": True,
    "study_time": 30,
    "study_bias": 10,
    "video_speed": 1,
    "jupiter_fallback": False,
    "exam_question_time": "3,3",
    "exam_submit_match_rate": 90,
    "max_workers": 5,
    "browser_path": "",
    "cdp_host": "",
    "cdp_port": 0,
    "debug": False,
    "login_timeout": 600,
}


def default_config_path() -> Path:
    return RUNTIME_DIR / CONFIG_NAME


def load_raw(path: Path | None = None) -> dict[str, Any]:
    target = path or default_config_path()
    if not target.exists():
        return {}
    with target.open("rb") as f:
        data = tomllib.load(f)
    if not isinstance(data, dict):
        raise ValueError(f"配置文件格式无效：{target}")
    return data


def is_account_valid(account: dict[str, Any]) -> bool:
    tenant = str(account.get("tenant_name") or "").strip()
    username = str(account.get("username") or "").strip()
    user_id = str(account.get("user_id") or "").strip()
    token = str(account.get("token") or "").strip()
    return bool(tenant) and (bool(username) or (bool(user_id) and bool(token)))


def merge_account(account: dict[str, Any], settings: dict[str, Any]) -> dict[str, Any]:
    merged = dict(settings)
    for key, value in account.items():
        if value is not None and value != "":
            merged[key] = value
    return merged


def parse_study_time(value: Any, bias_default: int = 10) -> tuple[int, int]:
    if value is None:
        return 30, max(0, bias_default)
    if isinstance(value, bool):
        raise ValueError("study_time 不能是布尔值")
    if isinstance(value, (int, float)):
        return max(0, int(value)), max(0, bias_default)
    parts = [part.strip() for part in str(value).split(",")]
    interval = max(0, int(parts[0]))
    if len(parts) > 1 and parts[1]:
        return interval, max(0, int(parts[1]))
    return interval, max(0, bias_default)


def as_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def mode_enabled(value: Any) -> bool:
    text = str(value if value is not None else "false").strip().lower()
    return text not in {"", "false", "0", "off", "no"}
