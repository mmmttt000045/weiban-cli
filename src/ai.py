"""DeepSeek V4 考试搜题。"""

from __future__ import annotations

import json
import os
import re
import time
from typing import Any

DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-v4-flash"
LEGACY_MODELS = {
    "deepseek-chat": "deepseek-v4-flash",
    "deepseek-reasoner": "deepseek-v4-pro",
}


def resolve_api_key(config: dict[str, Any]) -> str:
    return (
        str(config.get("api_key") or "").strip()
        or os.environ.get("DEEPSEEK_API_KEY", "").strip()
    )


def resolve_model(config: dict[str, Any]) -> tuple[str, str | None]:
    raw = str(config.get("model") or DEFAULT_MODEL).strip() or DEFAULT_MODEL
    mapped = LEGACY_MODELS.get(raw.lower())
    if mapped:
        return mapped, raw
    return raw, None


def resolve_base_url(config: dict[str, Any]) -> str:
    base = str(config.get("base_url") or DEFAULT_BASE_URL).strip().rstrip("/")
    if base.endswith("/chat/completions"):
        return base[: -len("/chat/completions")]
    return base or DEFAULT_BASE_URL


def _message_text(message: dict[str, Any]) -> str:
    content = message.get("content")
    if isinstance(content, str) and content.strip():
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                text = item.get("text") or item.get("content") or ""
                if text:
                    parts.append(str(text))
        return "".join(parts).strip()
    return ""


def parse_answers(content: str) -> list | None:
    json_str = content
    if "```" in json_str:
        match = re.search(r"```(?:json)?\s*(.*?)\s*```", json_str, re.DOTALL)
        if match:
            json_str = match.group(1).strip()
    try:
        data = json.loads(json_str)
        answers = data.get("answers", [])
        if isinstance(answers, list) and answers:
            return answers
    except (json.JSONDecodeError, TypeError):
        pass
    match = re.search(r'"answers"\s*:\s*\[([\d\s,]+)\]', json_str)
    if match:
        try:
            return [int(item) for item in match.group(1).split(",") if item.strip()]
        except (ValueError, TypeError):
            pass
    return None


def build_payload(question: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    model, _legacy = resolve_model(config)
    title = question.get("title", "")
    type_label = question.get("typeLabel", "未知")
    options = question.get("optionList", [])
    opt_count = len(options)
    options_str = "\n".join(
        f"{index + 1}. {opt['content']}" for index, opt in enumerate(options)
    )
    thinking = config.get("thinking")
    if thinking is None:
        thinking = False
    thinking_on = str(thinking).strip().lower() in {"1", "true", "yes", "on"}
    effort = str(config.get("reasoning_effort") or "low").strip().lower()
    if effort not in {"low", "high", "max"}:
        effort = "low"

    user_prompt = f"""根据题目和选项给出正确答案。

【题目类型】{type_label}
【题目】{title}
【选项】
{options_str}

规则：
1. 单选题/判断题：answers 只能有 1 个序号
2. 多选题：answers 包含所有正确选项序号
3. 序号从 1 开始，范围 1~{opt_count}
只输出一个 JSON 对象，不要输出其它文字：
{{"answers":[1],"reason":"简要理由"}}"""

    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "你是高校安全教育考试助手。只输出 JSON 对象。",
            },
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0,
        "response_format": {"type": "json_object"},
        "thinking": {"type": "enabled" if thinking_on else "disabled"},
        "max_tokens": 4096 if thinking_on else 1024,
    }
    if thinking_on:
        payload["reasoning_effort"] = effort
    return payload


def search_question(question: dict[str, Any], config: dict[str, Any], session, log) -> list:
    """Ask DeepSeek for option ids. Empty list means caller should fall back."""
    if not config or not config.get("enable"):
        return []

    api_key = resolve_api_key(config)
    if not api_key:
        log.warning("AI 搜题已启用，但未配置 api_key，也没有环境变量 DEEPSEEK_API_KEY")
        return []

    model, legacy = resolve_model(config)
    if legacy:
        log.warning(f"模型 {legacy} 已下线，自动改用 {model}")

    timeout = int(config.get("timeout") or 60)
    max_retries = max(1, int(config.get("max_retries") or 2))
    url = f"{resolve_base_url(config)}/chat/completions"
    payload = build_payload(question, config)
    options = question.get("optionList", [])
    opt_count = len(options)
    title = str(question.get("title") or "")
    log.info(f"AI 搜题（{model}）：{title[:40]}...")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    content = ""
    last_error = ""

    for attempt in range(1, max_retries + 1):
        try:
            response = session.post(url, headers=headers, json=payload, timeout=timeout)
            if response.status_code >= 400:
                last_error = f"HTTP {response.status_code}: {response.text[:300]}"
                raise ValueError(last_error)
            data = response.json()
            usage = data.get("usage") or {}
            if usage:
                log.debug(
                    "AI token 用量 — "
                    f"prompt: {usage.get('prompt_tokens', '?')}, "
                    f"completion: {usage.get('completion_tokens', '?')}, "
                    f"total: {usage.get('total_tokens', '?')}"
                )
            choices = data.get("choices") or []
            if not choices:
                raise ValueError(f"响应没有 choices：{str(data)[:200]}")
            content = _message_text(choices[0].get("message") or {})
            if not content:
                raise ValueError("响应 content 为空")
            break
        except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
            last_error = str(exc)
            if attempt < max_retries:
                wait = attempt * 2
                log.warning(f"AI 搜题第 {attempt} 次失败，{wait}s 后重试：{exc}")
                time.sleep(wait)
            else:
                log.error(f"AI 搜题失败（已重试 {max_retries} 次）：{exc}")
                return []

    if not content:
        log.error(f"AI 搜题没有返回内容：{last_error}")
        return []

    raw_indices = parse_answers(content)
    if raw_indices is None:
        log.warning(f"AI 返回无法解析：{content[:200]}")
        return []

    valid_ids = []
    for index in raw_indices:
        try:
            value = int(index)
        except (ValueError, TypeError):
            continue
        if 1 <= value <= opt_count:
            valid_ids.append(options[value - 1]["id"])
            log.info(f"AI 推荐：{value}. {options[value - 1]['content']}")
        else:
            log.warning(f"AI 返回序号 {value} 超出 1~{opt_count}，忽略")
    if not valid_ids:
        log.warning("AI 返回的答案未能匹配任何有效选项")
    return valid_ids
