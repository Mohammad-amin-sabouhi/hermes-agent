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
    "kilo": {
        "label": "Kilo AI Gateway (keyless cloud)",
        "base_url": "https://ai-gateway.kilo.ai/api/v1",
        "tone": "green",
        # Live free models from GET https://ai-gateway.kilo.ai/api/v1/models (isFree).
        # No API key is needed; anonymous calls are limited per IP (about 200/hour).
        "models": [
            ("kilo-auto/free", "Auto Free (rotates free models) — default"),
            ("openrouter/free", "OpenRouter Free Router"),
            ("nvidia/nemotron-3.5-super-vl:free", "Nemotron 3.5 Super VL"),
            ("nvidia/nemotron-3.5-lightning:free", "Nemotron 3.5 Lightning"),
            ("nvidia/nemotron-3-ultra-550b-a55b:free", "Nemotron 3 Ultra 550B"),
            ("nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free", "Nemotron 3 Nano Omni 30B"),
            ("upstage/solar-mini-4-5-free", "Solar Mini 4.5"),
            ("recursive/flint-v1.1:free", "Flint 1.1"),
            ("liquid/lfm-3-1.7b:free", "LFM 3 1.7B"),
            ("prime-intellect/intellect-4:free", "Intellect 4"),
        ],
    },
    "jarvisclaw": {
        "label": "JarvisClaw (keyless cloud)",
        "base_url": "https://api.jarvisclaw.ai/v1",
        "tone": "purple",
        "models": [("auto/free", "Auto Free")],
    },
    "apiaifree": {
        "label": "API AI Free (keyless cloud)",
        "base_url": "https://api.apiaifree.com/v1",
        "tone": "blue",
        "models": [("free-ai", "Free AI")],
    },
    "ovh": {
        "label": "OVHcloud AI Endpoints (keyless)",
        "base_url": "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1",
        "tone": "ice",
        "models": [
            ("gpt-oss-120b", "GPT-OSS 120B"),
            ("Qwen3.6-27B", "Qwen3.6 27B"),
            ("Qwen3.8-27B", "Qwen3.8 27B"),
        ],
    },
    "pollinations": {
        "label": "Pollinations (keyless cloud)",
        "base_url": "https://text.pollinations.ai/openai",
        "tone": "orange",
        # Pollinations Classic has been unstable for anonymous calls (broken alias);
        # kept only as an extra fallback behind Kilo/JarvisClaw/API AI Free.
        "models": [
            ("openai-fast", "OpenAI Fast"),
        ],
    },
    "ollama": {
        "label": "Ollama (local)",
        "base_url": "http://127.0.0.1:11434/v1",
        "tone": "blue",
        "models": [
            ("llama3.2:1b", "Llama 3.2 1B"),
            ("llama3.2:3b", "Llama 3.2 3B"),
            ("qwen2.5:1.5b", "Qwen 2.5 1.5B"),
            ("qwen2.5:3b", "Qwen 2.5 3B"),
            ("gemma2:2b", "Gemma 2 2B"),
            ("phi3:mini", "Phi 3 Mini"),
            ("mistral:7b", "Mistral 7B"),
        ],
    },
    "lmstudio": {
        "label": "LM Studio (local)",
        "base_url": "http://127.0.0.1:1234/v1",
        "tone": "purple",
        "models": [("__auto__", "Auto-detect local model")],
    },
    "llamacpp": {
        "label": "llama.cpp server (local)",
        "base_url": "http://127.0.0.1:8080/v1",
        "tone": "ice",
        "models": [("__auto__", "Auto-detect local model")],
    },
    "vllm": {
        "label": "vLLM (local)",
        "base_url": "http://127.0.0.1:8000/v1",
        "tone": "blue",
        "models": [("__auto__", "Auto-detect local model")],
    },
    "jan": {
        "label": "Jan (local)",
        "base_url": "http://127.0.0.1:1337/v1",
        "tone": "purple",
        "models": [("__auto__", "Auto-detect local model")],
    },
    "gpt4all": {
        "label": "GPT4All (local)",
        "base_url": "http://127.0.0.1:4891/v1",
        "tone": "green",
        "models": [("__auto__", "Auto-detect local model")],
    },
    "koboldcpp": {
        "label": "KoboldCpp (local)",
        "base_url": "http://127.0.0.1:5001/v1",
        "tone": "orange",
        "models": [("__auto__", "Auto-detect local model")],
    },
    "textgen": {
        "label": "Text Generation WebUI (local)",
        "base_url": "http://127.0.0.1:5000/v1",
        "tone": "yellow",
        "models": [("__auto__", "Auto-detect local model")],
    },
}

# Free plans that need a (free) API key. Stored through the bot/CLI as custom
# endpoints when the core has no native profile for that provider.
FREE_TIER_PROVIDERS: dict[str, dict[str, Any]] = {
    "groq": {
        "label": "Groq (free key)", "base_url": "https://api.groq.com/openai/v1",
        "key_env": "GROQ_API_KEY", "signup": "https://console.groq.com/keys", "tone": "yellow",
        "models": [
            ("openai/gpt-oss-120b", "GPT-OSS 120B"),
            ("openai/gpt-oss-20b", "GPT-OSS 20B"),
            ("qwen/qwen3.8-27b", "Qwen 3.8 27B"),
        ],
    },
    "gemini": {
        "label": "Google Gemini (free key)", "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "key_env": "GEMINI_API_KEY", "signup": "https://aistudio.google.com/apikey", "tone": "ice",
        "models": [
            ("gemini-3.8-flash", "Gemini 3.8 Flash"),
            ("gemini-3.6-flash", "Gemini 3.6 Flash"),
            ("gemini-3.5-flash-lite", "Gemini 3.5 Flash Lite"),
            ("gemini-3.1-flash-lite", "Gemini 3.1 Flash Lite"),
            ("gemini-3-flash-preview", "Gemini 3 Flash Preview"),
            ("gemini-2.5-flash-lite", "Gemini 2.5 Flash Lite"),
            ("gemini-helium", "Gemini Helium"),
        ],
    },
    "openrouter": {
        "label": "OpenRouter free models", "base_url": "https://openrouter.ai/api/v1",
        "key_env": "OPENROUTER_API_KEY", "signup": "https://openrouter.ai/keys", "tone": "purple",
        # Live list from https://openrouter.ai/api/v1/models (models ending in ":free").
        "models": [
            ("prime-intellect/intellect-4:free", "Intellect 4 (free)"),
            ("z-ai/glm-5.3:free", "GLM 5.3 (free)"),
            ("~z-ai/glm-latest:free", "GLM Latest (free)"),
            ("nvidia/nemotron-3.5-super-vl:free", "Nemotron 3.5 Super VL (free)"),
            ("nvidia/nemotron-3.5-lightning:free", "Nemotron 3.5 Lightning (free)"),
            ("nvidia/nemotron-3-ultra-550b-a55b:free", "Nemotron 3 Ultra 550B (free)"),
            ("nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free", "Nemotron 3 Nano Omni (free)"),
            ("google/gemma-4-31b-it:free", "Gemma 4 31B (free)"),
            ("google/gemma-4-26b-a4b-it:free", "Gemma 4 26B A4B (free)"),
            ("~recursive/flint-latest:free", "Flint Latest (free)"),
            ("recursive/flint-v1.1:free", "Flint v1.1 (free)"),
            ("scaledown/toolcall-fast:free", "ToolCall Fast (free)"),
            ("scaledown/toolcall:free", "ToolCall (free)"),
            ("liquid/lfm-3-1.7b:free", "LFM 3 1.7B (free)"),
        ],
    },
    "cerebras": {
        "label": "Cerebras (free key)", "base_url": "https://api.cerebras.ai/v1",
        "key_env": "CEREBRAS_API_KEY", "signup": "https://cloud.cerebras.ai/", "tone": "orange",
        "models": [
            ("gpt-oss-120b", "GPT-OSS 120B"),
            ("qwen-3.8-27b", "Qwen 3.8 27B"),
            ("inkling-2-small", "Inkling 2 Small"),
        ],
    },
    "huggingface": {
        "label": "Hugging Face (free credits key)", "base_url": "https://router.huggingface.co/v1",
        "key_env": "HF_TOKEN", "signup": "https://huggingface.co/settings/tokens", "tone": "yellow",
        "models": [
            ("deepseek-ai/DeepSeek-V4.1-Flash", "DeepSeek V4.1 Flash"),
            ("moonshotai/Kimi-K3.1-Pro", "Kimi K3.1 Pro"),
            ("Qwen/Qwen4-35B-A3B", "Qwen 4 35B A3B"),
            ("zai-org/GLM-5.3", "GLM 5.3"),
            ("google/gemma-4-31B-it", "Gemma 4 31B"),
            ("openai/gpt-oss-120b", "GPT-OSS 120B"),
            ("meta-llama/Llama-3.3-70B-Instruct", "Llama 3.3 70B"),
            ("Qwen/Qwen3-Coder-Next", "Qwen 3 Coder Next"),
            ("tencent/Hy4-flash", "Hunyuan 4 Flash"),
        ],
    },
    "nvidia": {
        "label": "NVIDIA NIM (free key)", "base_url": "https://integrate.api.nvidia.com/v1",
        "key_env": "NVIDIA_API_KEY", "signup": "https://build.nvidia.com/", "tone": "green",
        "models": [
            ("nvidia/nemotron-3-ultra-550b-a55b", "Nemotron 3 Ultra 550B"),
            ("nvidia/nemotron-3.5-super-vl-120b-a12b", "Nemotron 3.5 Super VL 120B"),
            ("nvidia/nemotron-3.5-lightning-30b-a3b", "Nemotron 3.5 Lightning 30B"),
            ("nvidia/nemotron-3-nano-omni-30b-a3b-reasoning", "Nemotron 3 Nano Omni"),
            ("nvidia/nemotron-3.5-bolt-e4b", "Nemotron 3.5 Bolt"),
            ("nvidia/nemotron-3.5-decision-8b", "Nemotron 3.5 Decision 8B"),
            ("moonshotai/kimi-k3.1-pro", "Kimi K3.1 Pro"),
            ("minimaxai/minimax-m3.1-flash", "MiniMax M3.1 Flash"),
            ("qwen/qwen4-35b-a3b", "Qwen 4 35B A3B"),
            ("z-ai/glm-5.3-flash", "GLM 5.3 Flash"),
            ("google/gemma-3-12b-it", "Gemma 3 12B"),
            ("google/gemma-3-4b-it", "Gemma 3 4B"),
            ("perplexity-ai/pplx-decider-v1.3", "PPLX Decider"),
            ("poolside/laguna-xs-2.1", "Laguna XS 2.1"),
            ("stepfun-ai/step-5-preview", "Step 5 Preview"),
            ("thinkingmachines/inkling-2-mini", "Inkling 2 Mini"),
            ("thinkingmachines/inkling-2-small", "Inkling 2 Small"),
        ],
    },
    "sambanova": {
        "label": "SambaNova (free key)", "base_url": "https://api.sambanova.ai/v1",
        "key_env": "SAMBANOVA_API_KEY", "signup": "https://cloud.sambanova.ai/apis", "tone": "red",
        "models": [
            ("GLM-5.3", "GLM 5.3"),
            ("MiniMax-M3.1-Flash", "MiniMax M3.1 Flash"),
            ("gemma-4-31B-it", "Gemma 4 31B"),
            ("gpt-oss-120b", "GPT-OSS 120B"),
        ],
    },
    "cohere": {
        "label": "Cohere (free trial key)", "base_url": "https://api.cohere.ai/compatibility/v1",
        "key_env": "COHERE_API_KEY", "signup": "https://dashboard.cohere.com/api-keys", "tone": "pink",
        "models": [
            ("command-a-plus-05-2026", "Command A+"),
            ("command-a-03-2025", "Command A"),
            ("command-a-reasoning-08-2025", "Command A Reasoning"),
            ("command-a-vision-07-2025", "Command A Vision"),
            ("north-mini-code-1.0", "North Mini Code"),
            ("command-r-plus-08-2024", "Command R+"),
            ("command-r-08-2024", "Command R"),
            ("command-r7b-12-2024", "Command R7B"),
        ],
    },
    "opencode-zen": {
        "label": "OpenCode Zen free models", "base_url": "https://opencode.ai/zen/v1",
        "key_env": "OPENCODE_ZEN_API_KEY", "signup": "https://opencode.ai/", "tone": "glass",
        "models": [
            ("big-pickle", "Big Pickle"),
            ("mimo-v2.6-flash-free", "MiMo V2.6 Flash (free)"),
            ("deepseek-v4.1-flash-free", "DeepSeek V4.1 Flash (free)"),
            ("nemotron-3.5-super-vl-free", "Nemotron 3.5 Super VL (free)"),
            ("nemotron-3.5-lightning-free", "Nemotron 3.5 Lightning (free)"),
            ("iceman-free", "Iceman (free)"),
            ("jev-1.13-free", "Jev 1.13 (free)"),
            ("hy4-flash-free", "Hy4 Flash (free)"),
        ],
    },
    "ollama-cloud": {
        "label": "Ollama Cloud (free key)", "base_url": "https://ollama.com/v1",
        "key_env": "OLLAMA_API_KEY", "signup": "https://ollama.com/settings/keys", "tone": "blue",
        "models": [
            ("gpt-oss:120b", "GPT-OSS 120B"),
            ("gpt-oss:20b", "GPT-OSS 20B"),
            ("qwen3-coder:480b", "Qwen3 Coder 480B"),
            ("deepseek-v3.1:671b", "DeepSeek V3.1 671B"),
            ("kimi-k2:1t", "Kimi K2 1T"),
            ("llama3.3:70b", "Llama 3.3 70B"),
        ],
    },
}

FREE_DEFAULT_PROVIDER = "kilo"
FREE_DEFAULT_BASE_URL = FREE_PROVIDERS[FREE_DEFAULT_PROVIDER]["base_url"]
FREE_DEFAULT_MODEL = FREE_PROVIDERS[FREE_DEFAULT_PROVIDER]["models"][0][0]
_CLOUD_FALLBACK_ORDER = ("kilo", "jarvisclaw", "apiaifree", "pollinations")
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


def free_tier_models() -> list[tuple[str, str, str]]:
    """[(provider_key, model_id, label), ...] for free plans that need a key."""
    out: list[tuple[str, str, str]] = []
    for key, info in FREE_TIER_PROVIDERS.items():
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
    return (FREE_PROVIDERS.get(provider_key) or FREE_TIER_PROVIDERS.get(provider_key)
            or FREE_PROVIDERS[FREE_DEFAULT_PROVIDER])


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
    used: set[str] = set()
    if model:
        # Exact keyless model matches (local servers race each other for "local-model").
        for key, info in FREE_PROVIDERS.items():
            if any(m == model for m, _ in info["models"]):
                targets.append((f"{key}/{model}", info["base_url"], model))
                used.add(key)
    # Race the main keyless cloud endpoints so a dead one never blocks the result.
    for key in _CLOUD_FALLBACK_ORDER:
        if key in used:
            continue
        info = FREE_PROVIDERS[key]
        first = info["models"][0][0]
        targets.append((f"{key}/{first}", info["base_url"], first))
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
