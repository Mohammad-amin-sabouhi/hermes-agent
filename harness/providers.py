"""Provider catalog and provider management for the Harness bot panel.

- ``KEY_PROVIDERS``: known providers with API keys (free plans and paid).
- ``list_custom_providers`` / ``save_custom_provider`` / ``delete_custom_provider``:
  manage ``custom_providers`` entries in ``config.yaml``.
- ``activate_model``: switch the main model/provider and persist a valid route.
- ``discover_models``: best-effort ``GET /models`` probe for new endpoints.
"""

from __future__ import annotations

import asyncio
import json
import re
from typing import Any

from harness import config_bridge as cfg
from harness.free_models import FREE_PROVIDERS, FREE_TIER_PROVIDERS

# Providers the core app already knows by slug (``model.provider = <native_id>``).
_NATIVE_IDS = {
    "openrouter": "openrouter",
    "huggingface": "huggingface",
    "nvidia": "nvidia",
    "opencode-zen": "opencode-zen",
    "ollama-cloud": "ollama-cloud",
    "deepseek": "deepseek",
    "xai": "xai",
    "openai-api": "openai-api",
    "anthropic": "anthropic",
}


def _models(provider_key: str, extra: list[str] | None = None) -> list[str]:
    rows = [m for m, _label in FREE_TIER_PROVIDERS.get(provider_key, {}).get("models", [])]
    for model in extra or []:
        if model not in rows:
            rows.append(model)
    return rows


KEY_PROVIDERS: dict[str, dict[str, Any]] = {}
for _key, _info in FREE_TIER_PROVIDERS.items():
    KEY_PROVIDERS[_key] = {
        "label": _info["label"],
        "base_url": _info["base_url"],
        "key_env": _info["key_env"],
        "signup": _info.get("signup", ""),
        "tone": _info.get("tone", "green"),
        "free": True,
        "native": _key in _NATIVE_IDS,
        "native_id": _NATIVE_IDS.get(_key, _key),
        "models": _models(_key),
    }

# Paid providers (kept for later use from the panel).
KEY_PROVIDERS.update({
    "openai-api": {
        "label": "OpenAI", "base_url": "https://api.openai.com/v1", "key_env": "OPENAI_API_KEY",
        "signup": "https://platform.openai.com/api-keys", "tone": "blue", "free": False,
        "native": True, "native_id": "openai-api",
        "models": ["gpt-4.1-mini", "gpt-4.1", "gpt-4o-mini", "gpt-4o", "o4-mini"],
    },
    "anthropic": {
        "label": "Anthropic", "base_url": "https://api.anthropic.com", "key_env": "ANTHROPIC_API_KEY",
        "signup": "https://console.anthropic.com/settings/keys", "tone": "orange", "free": False,
        "native": True, "native_id": "anthropic",
        "models": ["claude-sonnet-4-5", "claude-haiku-4-5", "claude-opus-4-1"],
    },
    "deepseek": {
        "label": "DeepSeek", "base_url": "https://api.deepseek.com/v1", "key_env": "DEEPSEEK_API_KEY",
        "signup": "https://platform.deepseek.com/", "tone": "blue", "free": False,
        "native": True, "native_id": "deepseek",
        "models": ["deepseek-chat", "deepseek-reasoner", "deepseek-flash", "deepseek-v4-pro"],
    },
    "xai": {
        "label": "xAI Grok", "base_url": "https://api.x.ai/v1", "key_env": "XAI_API_KEY",
        "signup": "https://console.x.ai/", "tone": "black", "free": False,
        "native": True, "native_id": "xai",
        "models": ["grok-4-fast", "grok-3-mini", "grok-4.6", "grok-4.5"],
    },
})

# Extra paid models for OpenRouter (the free list stays in FREE_TIER_PROVIDERS).
KEY_PROVIDERS["openrouter"]["models"] = [
    "openrouter/auto", *KEY_PROVIDERS["openrouter"]["models"],
]


def providers_with_keys() -> list[tuple[str, dict[str, Any]]]:
    return list(KEY_PROVIDERS.items())


def keyless_providers() -> list[tuple[str, dict[str, Any]]]:
    return list(FREE_PROVIDERS.items())


def env_name_for(provider_id: str) -> str:
    entry = KEY_PROVIDERS.get(provider_id)
    if entry:
        return str(entry.get("key_env") or "")
    return ""


def key_is_set(provider_id: str) -> bool:
    env = env_name_for(provider_id)
    return bool(env and cfg.get_env_value(env))


def slugify(name: str) -> str:
    raw = str(name or "").strip().lower()
    raw = re.sub(r"[^a-z0-9\u0600-\u06ff]+", "-", raw).strip("-")
    return raw or "provider"


def custom_slug(name: str, provider_key: str = "") -> str:
    try:
        from hermes_cli.providers import custom_provider_slug
        return custom_provider_slug(name, provider_key)
    except Exception:
        identity = (provider_key or name or "").strip().lower().replace(" ", "-")
        return identity if identity.startswith("custom:") else f"custom:{identity}"


def _custom_env_name(name: str) -> str:
    try:
        from hermes_cli.config_secret_refs import provider_name_key_env
        return provider_name_key_env(name)
    except Exception:
        return f"HERMES_PROVIDER_{slugify(name).upper().replace('-', '_')}_API_KEY"


def _model_list_from_entry(entry: dict[str, Any]) -> list[str]:
    raw = entry.get("models")
    markers = {"__explicit_model_allowlist__", "__discovered_model_catalog__"}
    models: list[str] = []
    if isinstance(raw, dict):
        models = [str(m) for m in raw if str(m) not in markers and str(m).strip()]
    elif isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict):
                model_id = str(item.get("id") or item.get("model") or "").strip()
            else:
                model_id = str(item).strip() if isinstance(item, str) else ""
            if model_id:
                models.append(model_id)
    default = str(entry.get("model") or entry.get("default_model") or "").strip()
    if default and default not in models:
        models.insert(0, default)
    return models


def _raw_custom_entries() -> list[dict[str, Any]]:
    raw = cfg.get_value("custom_providers", [])
    return [dict(e) for e in raw if isinstance(e, dict)] if isinstance(raw, list) else []


def list_custom_providers() -> list[dict[str, Any]]:
    """Saved custom providers from ``custom_providers`` (and ``providers``)."""
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for entry in _raw_custom_entries():
        name = str(entry.get("name") or "").strip()
        base_url = str(entry.get("base_url") or entry.get("api") or entry.get("url") or "").strip()
        if not name or not base_url:
            continue
        key_env = str(entry.get("key_env") or entry.get("api_key_env") or "").strip()
        api_key = str(entry.get("api_key") or "").strip()
        slug = custom_slug(name)
        if slug in seen:
            continue
        seen.add(slug)
        out.append({
            "slug": slug, "name": name, "base_url": base_url, "key_env": key_env,
            "api_key": api_key, "api_mode": str(entry.get("api_mode") or "").strip(),
            "model": str(entry.get("model") or entry.get("default_model") or "").strip(),
            "models": _model_list_from_entry(entry),
            "extra_headers": entry.get("extra_headers") if isinstance(entry.get("extra_headers"), dict) else {},
            "context_length": entry.get("context_length"),
            "discover_models": entry.get("discover_models"),
            "source": "custom_providers",
        })
    providers_cfg = cfg.get_value("providers", {})
    if isinstance(providers_cfg, dict):
        for pkey, entry in providers_cfg.items():
            if not isinstance(entry, dict):
                continue
            name = str(entry.get("name") or pkey).strip()
            base_url = str(entry.get("api") or entry.get("base_url") or entry.get("url") or "").strip()
            if not name or not base_url:
                continue
            slug = custom_slug(name, str(pkey))
            if slug in seen:
                continue
            seen.add(slug)
            out.append({
                "slug": slug, "name": name, "base_url": base_url,
                "key_env": str(entry.get("key_env") or entry.get("api_key_env") or "").strip(),
                "api_key": str(entry.get("api_key") or "").strip(),
                "api_mode": str(entry.get("api_mode") or entry.get("transport") or "").strip(),
                "model": str(entry.get("model") or entry.get("default_model") or "").strip(),
                "models": _model_list_from_entry(entry),
                "extra_headers": entry.get("extra_headers") if isinstance(entry.get("extra_headers"), dict) else {},
                "context_length": entry.get("context_length"),
                "discover_models": entry.get("discover_models"),
                "provider_key": str(pkey),
                "source": "providers",
            })
    return out


def find_custom_provider(slug_or_name: str) -> dict[str, Any] | None:
    wanted = str(slug_or_name or "").strip().lower()
    wanted_slug = wanted if wanted.startswith("custom:") else f"custom:{slugify(wanted)}"
    for entry in list_custom_providers():
        if entry["slug"].lower() == wanted_slug or entry["slug"].lower() == wanted:
            return entry
        if entry["name"].strip().lower() == wanted:
            return entry
    return None


def save_custom_provider(
    name: str,
    base_url: str,
    api_key: str = "",
    models: list[str] | None = None,
    api_mode: str = "",
    extra_headers: dict[str, str] | None = None,
    context_length: int | None = None,
    discover_models: bool | None = None,
    key_env: str = "",
) -> dict[str, Any]:
    """Create or update a ``custom_providers`` entry; returns the normalized row."""
    name = str(name or "").strip()
    base_url = str(base_url or "").strip().rstrip("/")
    entries = _raw_custom_entries()
    slug = custom_slug(name)
    model_list = [str(m).strip() for m in (models or []) if str(m).strip()]
    existing = next(
        (e for e in entries
         if custom_slug(str(e.get("name") or "")) == slug
         or str(e.get("base_url") or e.get("api") or e.get("url") or "").strip().rstrip("/") == base_url),
        None,
    )
    target = existing if existing is not None else {}
    if existing is None:
        target = {"name": name, "base_url": base_url}
    else:
        target["name"] = name
        target["base_url"] = base_url
        target.pop("api", None)
        target.pop("url", None)
    if api_key:
        env_name = str(target.get("key_env") or target.get("api_key_env") or "").strip() or _custom_env_name(name)
        if cfg.set_env_value(env_name, api_key):
            target["key_env"] = env_name
            target.pop("api_key_env", None)
            target.pop("api_key", None)
    elif key_env:
        target["key_env"] = key_env
        target.pop("api_key_env", None)
        target.pop("api_key", None)
    if model_list:
        models_field: dict[str, Any] = {}
        for model_id in model_list:
            models_field[model_id] = (
                {"context_length": context_length} if context_length and model_id == model_list[0] else {}
            )
        target["models"] = models_field
        target["model"] = model_list[0]
    if api_mode:
        target["api_mode"] = api_mode
    else:
        target.pop("api_mode", None)
    if extra_headers:
        target["extra_headers"] = {str(k): str(v) for k, v in extra_headers.items()}
    else:
        target.pop("extra_headers", None)
    if context_length:
        target["context_length"] = int(context_length)
    if discover_models is not None:
        target["discover_models"] = bool(discover_models)
    if existing is None:
        entries.append(target)
    cfg.set_top_level("custom_providers", entries)
    row = find_custom_provider(slug)
    return row or {
        "slug": slug, "name": name, "base_url": base_url, "key_env": str(target.get("key_env") or ""),
        "api_key": "", "api_mode": api_mode, "model": str(target.get("model") or ""),
        "models": model_list, "extra_headers": extra_headers or {}, "context_length": context_length,
    }


def delete_custom_provider(slug_or_name: str) -> tuple[bool, str]:
    entries = _raw_custom_entries()
    wanted = str(slug_or_name or "").strip().lower()
    kept: list[dict[str, Any]] = []
    removed_name = ""
    for entry in entries:
        name = str(entry.get("name") or "")
        entry_slug = custom_slug(name).lower()
        if not removed_name and (entry_slug == wanted or entry_slug == f"custom:{wanted}"
                                 or name.strip().lower() == wanted):
            removed_name = name or entry_slug
            continue
        kept.append(entry)
    if not removed_name:
        return False, ""
    cfg.set_top_level("custom_providers", kept)
    return True, removed_name


def save_api_key(provider_id: str, api_key: str) -> tuple[bool, str]:
    env = env_name_for(provider_id)
    if not env:
        return False, ""
    api_key = str(api_key or "").strip()
    if not api_key:
        return False, env
    return cfg.set_env_value(env, api_key), env


def _set_model_route(values: dict[str, Any], unset: tuple[str, ...]) -> bool:
    cfg.unset_values(list(unset))
    return cfg.set_values(values)


def _keyed_custom_entry(provider_id: str, info: dict[str, Any], model: str = "") -> dict[str, Any]:
    """Keep a custom_providers row for providers without a native profile."""
    models = list(info.get("models") or [])
    name = str(info.get("label") or provider_id).replace("(free key)", "").strip() or provider_id
    existing = find_custom_provider(custom_slug(name))
    if existing is None:
        # Only create the row if the user already stored a key.
        return {}
    return save_custom_provider(
        name=existing.get("name") or name,
        base_url=existing.get("base_url") or info.get("base_url", ""),
        models=models,
        api_mode=existing.get("api_mode") or "chat_completions",
        extra_headers=existing.get("extra_headers") or {},
        key_env=existing.get("key_env") or str(info.get("key_env") or ""),
    )


def activate_model(provider_id: str, model: str = "") -> tuple[bool, str]:
    """Switch the main model to *provider_id* / *model*. Returns ``(ok, error_code)``."""
    provider_id = str(provider_id or "").strip()
    model = str(model or "").strip()

    # Keyless free providers (Zuzo plan): provider harness-free + endpoint base_url.
    if provider_id == "harness-free" or provider_id in FREE_PROVIDERS:
        info = FREE_PROVIDERS.get(provider_id) or FREE_PROVIDERS["pollinations"]
        entries = [m for m, _label in info["models"]]
        if provider_id == "harness-free":
            base_url = info["base_url"]
            chosen = model or FREE_PROVIDERS["pollinations"]["models"][0][0]
        else:
            base_url = info["base_url"]
            chosen = model or (entries[0] if entries else "openai-fast")
        ok = _set_model_route(
            {"model.provider": "harness-free", "model.default": chosen, "model.base_url": base_url},
            ("model.api_key", "model.key_env", "model.api_key_env", "model.api_mode"),
        )
        return ok, "" if ok else "write failed"

    # Saved custom providers.
    if provider_id.lower().startswith("custom:"):
        entry = find_custom_provider(provider_id)
        if not entry:
            return False, "unknown provider"
        chosen = model or entry.get("model") or (entry["models"][0] if entry.get("models") else "")
        if not chosen:
            return False, "no model set for this provider"
        values: dict[str, Any] = {
            "model.provider": "custom",
            "model.default": chosen,
            "model.base_url": entry["base_url"],
        }
        if entry.get("key_env"):
            values["model.api_key"] = "${" + entry["key_env"] + "}"
        if entry.get("api_mode"):
            values["model.api_mode"] = entry["api_mode"]
        ok = _set_model_route(
            values,
            ("model.key_env", "model.api_key_env",) + (() if entry.get("api_mode") else ("model.api_mode",)),
        )
        if ok:
            _remember_default_model(entry, chosen)
        return ok, "" if ok else "write failed"

    info = KEY_PROVIDERS.get(provider_id)
    if not info:
        return False, "unknown provider"
    if not model:
        model = (info.get("models") or [""])[0]
    if not model:
        return False, "no model set for this provider"
    if not key_is_set(provider_id):
        return False, "key_missing"

    if info.get("native"):
        native_id = str(info.get("native_id") or provider_id)
        ok = _set_model_route(
            {"model.provider": native_id, "model.default": model},
            ("model.base_url", "model.api_key", "model.key_env", "model.api_key_env", "model.api_mode"),
        )
        return ok, "" if ok else "write failed"

    # No native profile: store/refresh a custom endpoint row and activate it.
    name = provider_id
    row = _keyed_custom_entry(provider_id, info, model)
    if not row:
        row = save_custom_provider(
            name=name,
            base_url=info["base_url"],
            models=list(info.get("models") or []),
            api_mode="chat_completions",
            key_env=str(info.get("key_env") or ""),
        )
    chosen = model or row.get("model") or ""
    if not chosen:
        return False, "no model set for this provider"
    values = {
        "model.provider": "custom",
        "model.default": chosen,
        "model.base_url": row["base_url"],
        "model.api_mode": row.get("api_mode") or "chat_completions",
    }
    if row.get("key_env"):
        values["model.api_key"] = "${" + row["key_env"] + "}"
    ok = _set_model_route(values, ("model.key_env", "model.api_key_env"))
    if ok:
        _remember_default_model(row, chosen)
    return ok, "" if ok else "write failed"


def _remember_default_model(entry: dict[str, Any], model: str) -> None:
    if entry.get("source") != "custom_providers":
        return
    entries = _raw_custom_entries()
    for item in entries:
        if custom_slug(str(item.get("name") or "")) == entry["slug"]:
            item["model"] = model
            models = item.get("models")
            if not isinstance(models, dict):
                models = {}
                item["models"] = models
            models.setdefault(model, {})
            break
    else:
        return
    cfg.set_top_level("custom_providers", entries)


def default_model_known(provider_id: str) -> bool:
    if provider_id in FREE_PROVIDERS or provider_id == "harness-free":
        return True
    if provider_id.lower().startswith("custom:"):
        entry = find_custom_provider(provider_id)
        return bool(entry and (entry.get("model") or entry.get("models")))
    info = KEY_PROVIDERS.get(provider_id)
    return bool(info and info.get("models"))


async def discover_models(base_url: str, api_key: str = "") -> list[str]:
    """Best-effort model list probe (``GET <base_url>/models``). Never raises."""
    url = str(base_url or "").rstrip("/") + "/models"
    headers = {"Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    try:
        import httpx
        async with httpx.AsyncClient(timeout=6.0, follow_redirects=True) as client:
            resp = await client.get(url, headers=headers)
            if resp.status_code >= 400:
                return []
            data = resp.json()
    except Exception:
        return []
    rows = data.get("data") if isinstance(data, dict) else data
    out: list[str] = []
    if isinstance(rows, list):
        for item in rows:
            if isinstance(item, dict):
                model_id = str(item.get("id") or item.get("name") or "").strip()
            else:
                model_id = str(item).strip()
            if model_id and model_id not in out:
                out.append(model_id)
    return out[:80]


def parse_extra_headers(raw: str) -> tuple[dict[str, str] | None, str]:
    """Parse JSON object or ``Key: Value`` lines. Returns ``(headers, error)``."""
    text = str(raw or "").strip()
    if not text:
        return {}, ""
    headers: dict[str, str] = {}
    if text.startswith("{"):
        try:
            parsed = json.loads(text)
        except Exception as exc:
            return None, str(exc)
        if not isinstance(parsed, dict):
            return None, "expected a JSON object"
        for key, value in parsed.items():
            if not str(key).strip():
                return None, "empty header name"
            headers[str(key).strip()] = str(value)
        return headers, ""
    for part in re.split(r"[\n;,]+", text):
        if not part.strip():
            continue
        key, sep, value = part.partition(":")
        if not sep or not key.strip():
            return None, "use JSON or Key: Value"
        headers[key.strip()] = value.strip()
    return headers, ""


def parse_context_length(raw: str) -> int | None:
    text = str(raw or "").strip().lower().replace(",", "")
    if not text:
        return None
    multiplier = 1
    if text.endswith("k"):
        multiplier, text = 1000, text[:-1]
    elif text.endswith("m"):
        multiplier, text = 1_000_000, text[:-1]
    try:
        value = int(float(text) * multiplier)
    except ValueError:
        return None
    return value if value > 0 else None


def is_skip(raw: str) -> bool:
    return str(raw or "").strip().lower() in {"skip", "-", "none", "no", "بدون", "خالی", ""}
