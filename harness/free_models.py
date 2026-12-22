"""Keyless ("free") model endpoints and fast text utilities.

No API key is needed. Harness races several lightweight endpoints at once and
returns the first answer, so a slow/dead site never blocks the bot:

- Pollinations text API (OpenAI-compatible, keyless, remote)
- Ollama on localhost (OpenAI-compatible, keyless)
- LM Studio on localhost (OpenAI-compatible, keyless)

Deterministic local fallbacks are used for cleaning and sorting text so those
actions stay instant even offline.
"""

from __future__ import annotations

import asyncio
import logging
import re
import unicodedata
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)

# Free provider catalog: short key -> metadata. Every entry is keyless.
FREE_PROVIDERS: dict[str, dict[str, Any]] = {
    "pollinations": {
        "label": "Pollinations (keyless cloud)",
        "base_url": "https://text.pollinations.ai/openai",
        "tone": "green",
        "models": [
            ("openai-fast", "OpenAI Fast"),
            ("openai", "OpenAI"),
            ("mistral", "Mistral"),
            ("qwen-coder", "Qwen Coder"),
        ],
    },
    "ollama": {
        "label": "Ollama (local)",
        "base_url": "http://127.0.0.1:11434/v1",
        "tone": "blue",
        "models": [
            ("llama3.2:1b", "Llama 3.2 1B"),
            ("qwen2.5:1.5b", "Qwen 2.5 1.5B"),
            ("gemma2:2b", "Gemma 2 2B"),
        ],
    },
    "lmstudio": {
        "label": "LM Studio (local)",
        "base_url": "http://127.0.0.1:1234/v1",
        "tone": "purple",
        "models": [
            ("local-model", "LM Studio Local Model"),
        ],
    },
}

FREE_DEFAULT_BASE_URL = FREE_PROVIDERS["pollinations"]["base_url"]
FREE_DEFAULT_MODEL = "openai-fast"
_TEXT_TIMEOUT = 9.0
_CLEAN_TIMEOUT = 4.0


@dataclass
class ToolResult:
    ok: bool
    text: str
    engine: str = "local"
    error: str | None = None


def flat_models() -> list[tuple[str, str, str]]:
    """[(provider_key, model_id, label), ...] for every keyless model."""
    out: list[tuple[str, str, str]] = []
    for key, info in FREE_PROVIDERS.items():
        for model_id, label in info["models"]:
            out.append((key, model_id, f"{info['label']} · {label}"))
    return out


def model_ids() -> list[str]:
    seen: list[str] = []
    for _key, model_id, _label in flat_models():
        if model_id not in seen:
            seen.append(model_id)
    return seen


def resolve_provider(provider_key: str) -> dict[str, Any]:
    return FREE_PROVIDERS.get(provider_key) or FREE_PROVIDERS["pollinations"]


# ── Local deterministic helpers ──────────────────────────────────────────────

_ZWNJ = "\u200c"
_ARABIC_TO_PERSIAN = str.maketrans({"ي": "ی", "ك": "ک", "ة": "ه", "ۀ": "ه", "ؤ": "و", "إ": "ا", "أ": "ا"})


def clean_local(text: str) -> str:
    text = unicodedata.normalize("NFC", text or "")
    text = text.replace("\ufeff", "").replace("\u0640", "")  # BOM, tatweel
    text = text.translate(_ARABIC_TO_PERSIAN)
    lines: list[str] = []
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = re.sub(r"[ \t\u00a0]+", " ", raw).strip()
        # Remove spaces before punctuation, normalize ZWNJ spacing.
        line = re.sub(r"\s+([,.!?;:،؛؟])", r"\1", line)
        line = re.sub(r"([،؛؟])(?=\S)", r"\1 ", line)
        line = re.sub(rf"(\S){_ZWNJ}+(\S)", r"\1" + _ZWNJ + r"\2", line)
        lines.append(line)
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def _sort_key(line: str) -> tuple[str, str]:
    norm = line.translate(_DIGITS).casefold()
    norm = re.sub(r"^[\W_]+", "", norm, flags=re.UNICODE)
    return (norm, line)


def sort_local(text: str, *, reverse: bool = False, unique: bool = True) -> str:
    items = [clean_local(line) for line in (text or "").replace("\r", "\n").split("\n")]
    items = [item for item in items if item]
    if unique:
        items = list(dict.fromkeys(items))
    items.sort(key=_sort_key, reverse=reverse)
    return "\n".join(items)


# ── Keyless model calls ──────────────────────────────────────────────────────

def _endpoints(model: str | None = None) -> list[tuple[str, str, str]]:
    """[(engine, base_url, model), ...] to race."""
    targets: list[tuple[str, str, str]] = []
    for key, info in FREE_PROVIDERS.items():
        models = info["models"]
        if model:
            wanted = [m for m, _label in models if m == model]
            if key != "pollinations" and wanted:
                targets.append((f"{key}/{wanted[0]}", info["base_url"], wanted[0]))
            continue
        if key == "pollinations":
            targets.append((f"{key}/{models[0][0]}", info["base_url"], models[0][0]))
    if model:
        targets.insert(0, (f"pollinations/{model}", FREE_PROVIDERS["pollinations"]["base_url"], model))
        # If the model belongs to a local provider, add that provider too.
        for key, info in FREE_PROVIDERS.items():
            if key == "pollinations":
                continue
            if any(m == model for m, _ in info["models"]):
                targets.append((f"{key}/{model}", info["base_url"], model))
    return targets


async def _chat_once(base_url: str, model: str, messages: list[dict[str, str]],
                     *, max_tokens: int = 1200, temperature: float = 0.2,
                     timeout: float = _TEXT_TIMEOUT) -> str:
    import httpx
    url = base_url.rstrip("/") + "/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "HarnessAgent/1.0",
        "Referer": "https://harness.local/",
    }
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        resp = await client.post(url, json=payload, headers=headers)
        if resp.status_code >= 400:
            # Pollinations also accepts a plain-text GET; use it as a fallback.
            if "text.pollinations.ai" in base_url:
                prompt = "\n\n".join(str(m.get("content") or "") for m in messages)
                get_resp = await client.get(
                    f"https://text.pollinations.ai/{prompt}",
                    params={"model": model}, headers=headers)
                if get_resp.status_code < 400 and get_resp.text.strip():
                    return get_resp.text.strip()
            raise RuntimeError(f"HTTP {resp.status_code}")
        data = resp.json()
    choices = data.get("choices") if isinstance(data, dict) else None
    if not choices:
        raise RuntimeError("empty response")
    message = choices[0].get("message") or {}
    content = message.get("content")
    if isinstance(content, list):
        content = "".join(str(part.get("text") or "") for part in content if isinstance(part, dict))
    text = str(content or "").strip()
    if not text:
        raise RuntimeError("empty content")
    return text


async def race_chat(messages: list[dict[str, str]], *, model: str | None = None,
                    max_tokens: int = 1200, timeout: float = _TEXT_TIMEOUT) -> tuple[str, str]:
    """Race keyless endpoints and return the first successful ``(text, engine)``."""
    targets = _endpoints(model)
    if not targets:
        raise RuntimeError("no free endpoint configured")
    tasks: dict[asyncio.Task[str], str] = {}
    for engine, base_url, target_model in targets:
        task = asyncio.create_task(_chat_once(
            base_url, target_model, messages, max_tokens=max_tokens, timeout=timeout))
        tasks[task] = engine
    last_error: str | None = None
    try:
        pending = set(tasks)
        while pending:
            done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                exc = task.exception()
                if exc is None:
                    return task.result(), tasks[task]
                last_error = str(exc)
    finally:
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
    raise RuntimeError(last_error or "all free endpoints failed")


# ── Fast text tools ──────────────────────────────────────────────────────────

_TEXT_PROMPTS = {
    "clean": "Clean up this text: fix spacing, punctuation and Persian/Arabic characters. Keep the meaning and language. Return only the cleaned text.",
    "edit": "Edit this text for clarity and correctness. Keep the original language and meaning. Return only the edited text.",
    "sort": "Sort the lines of this text alphabetically (Persian-aware). Return only the sorted lines.",
    "summary": "Summarize this text in 3-5 short lines, in the same language as the input. Return only the summary.",
    "translate": "Translate this text to English. Return only the translation.",
    "markdown": "Format this text as clean Markdown. Return only the result.",
}

_FALLBACK_KINDS = {"clean", "sort"}


async def run_tool(kind: str, text: str, *, model: str | None = None) -> ToolResult:
    """Run a lightweight text task; returns local fallback when the model is slow."""
    kind = (kind or "").strip().lower()
    raw = (text or "").strip()
    if not raw:
        return ToolResult(False, "", "none", "empty text")
    local_value: str | None = None
    if kind == "clean":
        local_value = clean_local(raw)
    elif kind == "sort":
        local_value = sort_local(raw)
    prompt = _TEXT_PROMPTS.get(kind)
    if prompt is None:
        return ToolResult(False, "", "none", f"unknown tool: {kind}")
    timeout = _CLEAN_TIMEOUT if kind in _FALLBACK_KINDS else _TEXT_TIMEOUT
    messages = [
        {"role": "system", "content": "You are a fast, precise text utility. Output only the requested result, no explanations."},
        {"role": "user", "content": f"{prompt}\n\n---\n{raw}"},
    ]
    try:
        result, engine = await asyncio.wait_for(race_chat(messages, model=model, timeout=timeout), timeout=timeout + 1.0)
        if result.strip():
            return ToolResult(True, result.strip(), engine)
    except Exception as exc:
        logger.debug("Free text tool %s failed: %s", kind, exc)
        if local_value is not None:
            return ToolResult(True, local_value, "local")
        return ToolResult(False, "", "none", str(exc) or "free endpoint unavailable")
    if local_value is not None:
        return ToolResult(True, local_value, "local")
    return ToolResult(False, "", "none", "free endpoint unavailable")
