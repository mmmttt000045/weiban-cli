#!/usr/bin/env python3
"""安全微伴命令行：浏览器登录、课程与考试接口。"""

from __future__ import annotations

import argparse
import sys
import threading
import tomllib
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from loguru import logger

__version__ = "1.1.0"

from client import WeBanClient
from config import (
    DEFAULTS,
    as_bool,
    default_config_path,
    is_account_valid,
    load_raw,
    merge_account,
    mode_enabled,
    parse_study_time,
)
import status
from paths import LOG_PATH
from session import browser_login, clear_session, load_session, save_session

_SYNC_LOCK = threading.Lock()


def setup_logger(debug: bool = False):
    logger.remove()
    stderr_fmt = (
        "<green>{time:HH:mm:ss}</green> | <level>{level:<7}</level> | <level>{message}</level>"
    )
    file_fmt = (
        "{time:YYYY-MM-DD HH:mm:ss} | {level:<7} | "
        "{name}:{function}:{line} | {message}"
    )
    logger.add(sys.stderr, level="DEBUG" if debug else "INFO", format=stderr_fmt)
    logger.add(
        str(LOG_PATH),
        level="DEBUG",
        format=file_fmt,
        retention="3 days",
        encoding="utf-8",
    )
    bound = logger.bind(account="cli")

    def _touch(_message):
        status.mark_log()

    logger.add(_touch, level="INFO")
    return bound


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="安全微伴命令行：Chrome 登录，或按 config.toml 调用课程与考试接口",
        epilog="使用前请阅读 README 免责声明。不要提交 config.toml、.session.json 或运行日志。",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="配置文件路径，默认当前目录 config.toml",
    )
    parser.add_argument("--interval", type=int, default=None, help="每门课最少学习秒数，默认 30")
    parser.add_argument("--bias", type=int, default=None, help="额外随机等待上限秒数，默认 10")
    parser.add_argument("--login-timeout", type=int, default=None, help="等待登录的秒数，默认 600")
    parser.add_argument("--relogin", action="store_true", help="忽略本地会话，重新打开浏览器登录")
    parser.add_argument("--no-study", action="store_true", help="跳过课程学习")
    parser.add_argument("--exam", action="store_true", help="学完后自动考试")
    parser.add_argument("--no-exam", action="store_true", help="跳过考试，覆盖配置文件里的考试设置")
    parser.add_argument("--exam-only", action="store_true", help="只调用考试接口，不处理课程学习")
    parser.add_argument(
        "--exam-mode",
        choices=("true", "perfect", "force"),
        default=None,
        help="考试模式：true 常规 / perfect 未达目标分则再考 / force 忽略已完成状态",
    )
    parser.add_argument(
        "--random-answer",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="题库未命中时是否随机作答",
    )
    parser.add_argument("--exam-time", default=None, help="每题等待秒数，格式 基础,随机上限")
    parser.add_argument("--exam-match", type=int, default=None, help="允许交卷的最低题库匹配率")
    parser.add_argument("--video-speed", type=float, default=None, help="视频课等待倍速，0 表示只按 --interval")
    parser.add_argument("--debug", action="store_true", help="输出接口调试日志")
    parser.add_argument("--ai", action="store_true", help="题库未命中时用 DeepSeek 搜题")
    parser.add_argument(
        "--ai-model",
        default=None,
        help="DeepSeek 模型，默认 deepseek-v4-flash，也可 deepseek-v4-pro",
    )
    parser.add_argument("--version", action="version", version=f"weiban {__version__}")
    return parser.parse_args(argv)


def _display_name(user: dict) -> str:
    return str(user.get("realName") or user.get("userName") or user.get("userId"))


def apply_cli(settings: dict[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    merged = dict(settings)
    if args.login_timeout is not None:
        merged["login_timeout"] = args.login_timeout
    if args.exam_mode is not None:
        merged["exam_mode"] = args.exam_mode
    if args.random_answer is not None:
        merged["random_answer"] = args.random_answer
    if args.exam_time is not None:
        merged["exam_question_time"] = args.exam_time
    if args.exam_match is not None:
        merged["exam_submit_match_rate"] = args.exam_match
    if args.video_speed is not None:
        merged["video_speed"] = args.video_speed
    if args.debug:
        merged["debug"] = True

    ai = dict(merged.get("ai") or {})
    if args.ai:
        ai["enable"] = True
    if args.ai_model:
        ai["model"] = args.ai_model
    merged["ai"] = ai

    interval, bias = parse_study_time(
        merged.get("study_time"),
        int(merged.get("study_bias", DEFAULTS["study_bias"])),
    )
    if args.interval is not None:
        interval = max(0, args.interval)
    if args.bias is not None:
        bias = max(0, args.bias)
    merged["interval"] = interval
    merged["bias"] = bias
    return merged


def resolve_tasks(settings: dict[str, Any], args: argparse.Namespace) -> tuple[bool, bool, str]:
    study_mode = str(settings.get("study_mode") or "true")
    exam_mode = str(settings.get("exam_mode") or "false")
    if args.exam_mode is not None:
        exam_mode = args.exam_mode
    elif args.exam and not mode_enabled(exam_mode):
        exam_mode = "true"

    do_study = mode_enabled(study_mode) and not args.no_study and not args.exam_only
    do_exam = not args.no_exam and (args.exam or args.exam_only or mode_enabled(exam_mode))
    return do_study, do_exam, exam_mode


def resolve_browser_user(settings: dict[str, Any], args: argparse.Namespace, log) -> dict | None:
    user = None if args.relogin else load_session()
    if user:
        log.info(f"使用已保存会话：{_display_name(user)}")
        return user
    try:
        user = browser_login(int(settings.get("login_timeout") or 600), log)
        save_session(user)
        return user
    except Exception:
        log.exception("打开浏览器或登录失败")
        return None


def build_client(
    settings: dict[str, Any],
    log,
    *,
    user: dict | None = None,
) -> WeBanClient:
    tenant_name = str(settings.get("tenant_name") or "").strip()
    if user:
        tenant_name = tenant_name or str(user.get("tenantName") or "").strip()
    if not tenant_name:
        raise ValueError("没有学校名称。请在 config.toml 填写 tenant_name，或加 --relogin 重新登录")

    kwargs: dict[str, Any] = {
        "log": log,
        "debug": as_bool(settings.get("debug"), False),
        "video_speed": float(settings.get("video_speed") or 1),
        "jupiter_fallback": as_bool(settings.get("jupiter_fallback"), False),
        "browser_path": str(settings.get("browser_path") or "") or None,
        "cdp_host": str(settings.get("cdp_host") or "") or None,
        "cdp_port": int(settings.get("cdp_port") or 0) or None,
        "ai_config": settings.get("ai") or {},
    }

    if user:
        client = WeBanClient(
            tenant_name,
            user={"userId": user["userId"], "token": user["token"]},
            **kwargs,
        )
        if user.get("tenantCode"):
            client.api.set_tenant_code(str(user["tenantCode"]))
            client.tenant_code = str(user["tenantCode"])
        return client

    user_id = str(settings.get("user_id") or "").strip()
    token = str(settings.get("token") or "").strip()
    username = str(settings.get("username") or "").strip()
    password = str(settings.get("password") or "") or username
    if user_id and token:
        return WeBanClient(
            tenant_name,
            user={"userId": user_id, "token": token},
            **kwargs,
        )
    if username:
        return WeBanClient(tenant_name, username, password, **kwargs)
    raise ValueError("账号配置不完整：需要 username，或同时提供 user_id 和 token")


def run_one(
    settings: dict[str, Any],
    args: argparse.Namespace,
    log,
    *,
    user: dict | None = None,
    use_browser_session: bool = False,
) -> bool:
    do_study, do_exam, exam_mode = resolve_tasks(settings, args)
    if not do_study and not do_exam:
        log.error("没有要执行的任务。检查 study_mode / exam_mode，或加上 --exam")
        return False

    try:
        client = build_client(settings, log, user=user)
        if not client.login():
            log.error("登录失败。浏览器会话可加 --relogin，账号登录请检查 config.toml")
            if use_browser_session:
                clear_session()
            return False
        log.debug("模拟打开首页")
        client.simulate_home_page()

        if do_exam:
            log.info("同步题库")
            with _SYNC_LOCK:
                client.sync_answers()

        if do_study:
            interval = int(settings["interval"])
            bias = int(settings["bias"])
            study_mode = "force" if str(settings.get("study_mode")) == "force" else "true"
            status.set_status("学习中")
            log.info(f"开始学习，每门课 {interval}+0~{bias} 秒")
            client.exam_mode = exam_mode if do_exam else "false"
            client.run_study(f"{interval},{bias}", study_mode)

        if do_exam:
            status.set_status("考试中")
            log.info(f"开始考试（模式: {exam_mode}）")
            client.run_exam(
                exam_mode=exam_mode,
                random_answer=as_bool(settings.get("random_answer"), True),
                exam_question_time=str(settings.get("exam_question_time") or "3,3"),
                exam_submit_match_rate=int(settings.get("exam_submit_match_rate") or 90),
            )
            log.info("考试后再次同步题库")
            with _SYNC_LOCK:
                client.sync_answers()
    except PermissionError as exc:
        log.error(str(exc))
        if use_browser_session:
            clear_session()
        return False
    except ValueError as exc:
        log.error(str(exc))
        return False
    except Exception:
        log.exception("任务执行出错")
        return False

    if do_study and do_exam:
        log.success("本轮结束")
    elif do_exam:
        log.success("本轮考试结束")
    else:
        log.success("本轮课程流程结束")
    return True


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    config_path = args.config or default_config_path()
    if args.config and not args.config.exists():
        print(f"找不到配置文件：{args.config}", file=sys.stderr)
        return 2
    try:
        raw = load_raw(config_path if config_path.exists() else None)
    except (OSError, tomllib.TOMLDecodeError, ValueError) as exc:
        print(f"读取配置失败：{exc}", file=sys.stderr)
        return 2

    base_settings = {**DEFAULTS, **(raw.get("settings") or {})}
    base_settings["ai"] = raw.get("ai") or {}
    accounts = [item for item in (raw.get("account") or []) if isinstance(item, dict)]
    valid_accounts = [item for item in accounts if is_account_valid(item)]

    preview = apply_cli(base_settings, args)
    log = setup_logger(debug=as_bool(preview.get("debug"), False))
    status.start(log.info)
    status.set_status("启动")
    try:
        return _run(args, raw, base_settings, preview, valid_accounts, config_path, log)
    finally:
        status.stop()


def _run(args, raw, base_settings, preview, valid_accounts, config_path, log) -> int:
    log.info(f"安全微伴 CLI {__version__}")
    log.info("使用前请阅读 README 免责声明。")
    if config_path.exists():
        log.info(f"已加载配置：{config_path}")
    else:
        log.info("未找到 config.toml，使用命令行默认值。可复制 config.example.toml")

    if valid_accounts:
        jobs = []
        for index, account in enumerate(valid_accounts, start=1):
            settings = apply_cli(merge_account(account, base_settings), args)
            name = (
                str(account.get("username") or account.get("user_id") or f"account_{index}")
            )
            jobs.append((name, settings))

        max_workers = min(len(jobs), max(1, int(preview.get("max_workers") or 1)))
        use_threads = len(jobs) > 1 and max_workers > 1
        ok = 0
        if use_threads:
            log.info(f"{len(jobs)} 个账号，最多 {max_workers} 个并发")
            with ThreadPoolExecutor(max_workers=max_workers) as pool:
                futures = {
                    pool.submit(
                        run_one,
                        settings,
                        args,
                        logger.bind(account=name),
                    ): name
                    for name, settings in jobs
                }
                for future in as_completed(futures):
                    if future.result():
                        ok += 1
        else:
            for name, settings in jobs:
                if run_one(settings, args, logger.bind(account=name)):
                    ok += 1
        if ok != len(jobs):
            log.error(f"完成 {ok}/{len(jobs)} 个账号")
            return 1
        return 0

    settings = apply_cli(base_settings, args)
    tenant_from_config = str(settings.get("tenant_name") or "").strip()
    user = resolve_browser_user(settings, args, log)
    if user is None:
        return 1
    if tenant_from_config:
        settings["tenant_name"] = tenant_from_config
    if not run_one(settings, args, log, user=user, use_browser_session=True):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
