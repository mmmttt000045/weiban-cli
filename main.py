#!/usr/bin/env python3
# Copyright (C) 2026 MingTai
# SPDX-License-Identifier: GPL-3.0-or-later
"""安全微伴命令行刷课。

在弹出的 Chrome 里登录一次后，脚本会保存会话并自动完成未学课程。
当前版本只刷课，不自动考试。
"""

__author__ = "MingTai"
__version__ = "1.0.0"

import argparse
import json
import sys
import time
from pathlib import Path

from loguru import logger
from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

ROOT = Path(__file__).resolve().parent
VENDOR = ROOT / "vendor" / "WeBan"
if str(VENDOR) not in sys.path:
    sys.path.insert(0, str(VENDOR))

from client import WeBanClient  # noqa: E402

LOGIN_URL = "https://weiban.mycourse.cn/#/login"
PROFILE_DIR = ROOT / ".chrome-profile"
SESSION_PATH = ROOT / ".session.json"
LOG_PATH = ROOT / "运行日志.txt"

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


def setup_logger():
    logger.remove()
    logger.add(sys.stderr, level="INFO")
    logger.add(str(LOG_PATH), level="DEBUG", retention="3 days", encoding="utf-8")
    return logger.bind(account="cli")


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
    SESSION_PATH.write_text(json.dumps(keep, ensure_ascii=False, indent=2), encoding="utf-8")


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


def wait_for_login(driver, timeout: int, log) -> dict:
    log.info("请在弹出的 Chrome 里完成登录（选学校 / 账号密码 / 验证码）")
    log.info("登录成功后不用关浏览器，脚本会自动继续")
    deadline = time.time() + timeout
    last_hint = 0
    while time.time() < deadline:
        user = extract_user(driver)
        if user:
            name = user.get("realName") or user.get("userName") or user.get("userId")
            school = user.get("tenantName") or user.get("tenantCode")
            log.success(f"登录成功：{name} @ {school}")
            return user
        now = time.time()
        if now - last_hint > 15:
            log.info(f"仍在等待登录… 剩余 {int(deadline - now)} 秒")
            last_hint = now
        time.sleep(2)
    raise TimeoutError("等待登录超时。请重新运行，并在时限内完成登录。")


def open_chrome() -> webdriver.Chrome:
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
    return driver


def browser_login(timeout: int, log) -> dict:
    driver = None
    try:
        driver = open_chrome()
        return wait_for_login(driver, timeout, log)
    finally:
        if driver is not None:
            try:
                driver.quit()
            except WebDriverException:
                pass


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="安全微伴命令行刷课（只刷课，不考试）",
        epilog="仅供学习交流，后果自负。不要提交 .session.json 或运行日志。",
    )
    parser.add_argument("--interval", type=int, default=30, help="每门课最少学习秒数，默认 30")
    parser.add_argument("--bias", type=int, default=10, help="额外随机等待上限秒数，默认 10")
    parser.add_argument("--login-timeout", type=int, default=600, help="等待登录的秒数，默认 600")
    parser.add_argument("--relogin", action="store_true", help="忽略本地会话，重新打开浏览器登录")
    return parser.parse_args()


def main() -> int:
    log = setup_logger()
    args = parse_args()
    log.info(f"安全教育刷课 CLI {__version__}")
    log.info("仅供学习交流，后果自负。间隔太短可能不计进度或触发风控。")

    user = None if args.relogin else load_session()
    if user:
        name = user.get("realName") or user.get("userName") or user.get("userId")
        log.info(f"使用已保存会话：{name}")
    else:
        try:
            user = browser_login(args.login_timeout, log)
            save_session(user)
        except Exception:
            log.exception("打开浏览器或登录失败")
            return 1

    tenant_name = (user.get("tenantName") or "").strip()
    if not tenant_name:
        log.error("登录信息里没有学校名称，请加 --relogin 重新登录")
        return 1

    try:
        client = WeBanClient(
            tenant_name,
            user={"userId": user["userId"], "token": user["token"]},
            log=log,
            video_speed=1,
        )
        if user.get("tenantCode"):
            client.api.set_tenant_code(str(user["tenantCode"]))
            client.tenant_code = str(user["tenantCode"])
        if not client.login():
            log.error("会话失效，请加 --relogin 重新登录")
            SESSION_PATH.unlink(missing_ok=True)
            return 1
        log.info("模拟打开首页")
        client.simulate_home_page()
        study_time = f"{args.interval},{args.bias}"
        log.info(f"开始学习，每门课 {args.interval}+0~{args.bias} 秒")
        client.run_study(study_time, "true")
    except PermissionError as exc:
        log.error(str(exc))
        SESSION_PATH.unlink(missing_ok=True)
        return 1
    except Exception:
        log.exception("刷课过程出错")
        return 1

    log.success("本轮刷课结束。当前命令行只处理课程，不自动考试。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
