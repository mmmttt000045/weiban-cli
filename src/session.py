"""Chrome login and local session persistence."""

from __future__ import annotations

import json
import time

from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

import status
from paths import PROFILE_DIR, SESSION_PATH

LOGIN_URL = "https://weiban.mycourse.cn/#/login"

EXTRACT_JS = """
const dump = {};
try {
  for (let i = 0; i < localStorage.length; i++) {
    const k = localStorage.key(i);
    dump['local:' + k] = localStorage.getItem(k);
  }
} catch (e) {}
try {
  for (let i = 0; i < sessionStorage.length; i++) {
    const k = sessionStorage.key(i);
    dump['session:' + k] = sessionStorage.getItem(k);
  }
} catch (e) {}
return dump;
"""


def _parse_user_blob(raw: str) -> dict | None:
    try:
        data = json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    if isinstance(data.get("data"), dict) and data["data"].get("token"):
        data = data["data"]
    token = data.get("token") or data.get("xToken") or data.get("X-Token")
    user_id = data.get("userId") or data.get("userid") or data.get("user_id")
    tenant = data.get("tenantCode") or data.get("tenant_code")
    if token and user_id:
        data["token"] = token
        data["userId"] = user_id
        if tenant:
            data["tenantCode"] = tenant
        return data
    return None


def extract_user(driver) -> dict | None:
    try:
        dump = driver.execute_script(EXTRACT_JS) or {}
    except WebDriverException:
        return None

    candidate = None
    tokens: dict[str, str] = {}
    ids: dict[str, str] = {}
    tenants: dict[str, str] = {}
    for key, value in dump.items():
        if not value:
            continue
        parsed = _parse_user_blob(value)
        if parsed and not candidate:
            candidate = parsed
        low = key.lower()
        raw = value.strip().strip('"')
        if "token" in low and len(raw) > 8 and "{" not in raw:
            tokens[key] = raw
        if "userid" in low.replace("_", "") and "{" not in raw:
            ids[key] = raw
        if "tenantcode" in low.replace("_", "") and "{" not in raw:
            tenants[key] = raw

    if candidate is None and tokens and ids:
        candidate = {
            "token": next(iter(tokens.values())),
            "userId": next(iter(ids.values())),
        }
    if candidate is not None and not candidate.get("tenantCode") and tenants:
        candidate["tenantCode"] = next(iter(tenants.values()))
    if (
        candidate
        and candidate.get("token")
        and candidate.get("userId")
        and candidate.get("tenantCode")
    ):
        return candidate
    return None


def save_session(user: dict) -> None:
    keep = {
        "userId": user.get("userId"),
        "token": user.get("token"),
        "tenantCode": user.get("tenantCode"),
        "tenantName": user.get("tenantName"),
        "realName": user.get("realName"),
        "userName": user.get("userName"),
    }
    SESSION_PATH.write_text(
        json.dumps(keep, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def load_session() -> dict | None:
    if not SESSION_PATH.exists():
        return None
    try:
        data = json.loads(SESSION_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if data.get("userId") and data.get("token") and data.get("tenantCode"):
        return data
    return None


def clear_session() -> None:
    SESSION_PATH.unlink(missing_ok=True)


def wait_for_login(driver, timeout: int, log) -> dict:
    log.info("请在弹出的 Chrome 里完成登录（选学校 / 账号密码 / 验证码）")
    log.info("登录成功后不用关浏览器，脚本会自动继续")
    deadline = time.time() + timeout
    last_hint = time.time()
    status.set_status("等待登录")
    while time.time() < deadline:
        user = extract_user(driver)
        if user:
            name = user.get("realName") or user.get("userName") or user.get("userId")
            school = user.get("tenantName") or user.get("tenantCode")
            log.success(f"登录成功：{name} @ {school}")
            return user
        now = time.time()
        left = int(deadline - now)
        status.set_status(f"等待登录 · 剩余 {status.format_duration(left)}")
        if now - last_hint >= status.INTERVAL:
            log.info(f"仍在等待登录 · 剩余 {status.format_duration(left)}")
            last_hint = now
        time.sleep(2)
    raise TimeoutError("等待登录超时。请重新运行，并在时限内完成登录。")


def open_chrome(*, fresh: bool = False) -> webdriver.Chrome:
    PROFILE_DIR.mkdir(exist_ok=True)
    options = Options()
    options.add_argument(f"--user-data-dir={PROFILE_DIR}")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--no-first-run")
    options.add_argument("--no-default-browser-check")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    driver = webdriver.Chrome(service=Service(), options=options)
    driver.set_page_load_timeout(60)
    driver.get(LOGIN_URL)
    if fresh:
        try:
            driver.execute_script(
                "try{localStorage.clear()}catch(e){};"
                "try{sessionStorage.clear()}catch(e){};"
            )
        except WebDriverException:
            pass
        driver.get(LOGIN_URL)
    return driver


def browser_login(timeout: int, log) -> dict:
    driver = None
    try:
        driver = open_chrome(fresh=True)
        return wait_for_login(driver, timeout, log)
    finally:
        if driver is not None:
            try:
                driver.quit()
            except WebDriverException:
                pass
