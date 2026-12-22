"""Harness Agent bot control panel (Telegram + Bale).

Every view returns a :class:`PanelReply` with HTML text and a colored inline
keyboard. The panel can configure language, main model, providers (API keys,
free plans, custom endpoints), keyless free models, settings, tools, speed and
shows live status. Normal chat still goes to the agent; only panel commands,
``hx:`` button taps and active wizard answers are handled here.
"""

from __future__ import annotations

import html
import logging
from dataclasses import dataclass
from typing import Any

from harness import BRAND, config_bridge as cfg, free_models, providers, relay
from harness.i18n import LANG_FLAGS, LANG_NAMES, get_lang, normalize_lang, set_lang, t
from harness.keyboards import btn, rows

logger = logging.getLogger(__name__)


@dataclass
class PanelReply:
    text: str
    keyboard: list[list[dict[str, str]]] | None = None
    toast: str | None = None
    alert: bool = False
    parse_mode: str = "HTML"


_PERSIAN_COMMANDS = {
    "پنل": "/panel",
    "منو": "/panel",
    "تنظیمات": "/settings",
    "زبان": "/lang",
    "مدل‌ها": "/models",
    "مدل ها": "/models",
    "رایگان": "/free",
    "ارائه‌دهنده‌ها": "/providers",
    "ارائه دهنده ها": "/providers",
    "ارائه‌دهنده": "/providers",
    "وضعیت": "/hstatus",
    "راهنما": "/help",
    "لغو": "/cancel",
    "تمیز": "/clean",
    "مرتب": "/sort",
    "ویرایش": "/edit",
    "خلاصه": "/summary",
    "ترجمه": "/translate",
}

TOOL_COMMANDS = {
    "/clean": "clean",
    "/edit": "edit",
    "/sort": "sort",
    "/summary": "summary",
    "/translate": "translate",
    "/markdown": "markdown",
}

_PANEL_COMMANDS = {
    "/start", "/menu", "/panel", "/hpanel", "/settings", "/lang", "/language",
    "/free", "/models", "/providers", "/provider", "/addprovider", "/add",
    "/freetier", "/cancel", "/hstatus", "/help", "/harness", "/reset",
}

# Provider page model lists: (platform, chat) -> (provider_key, [models]).
_MODEL_PAGES: dict[tuple[str, str], tuple[str, list[str]]] = {}
# Text wizards: (platform, chat) -> {"flow": "custom"|"api_key", ...}.
_STATES: dict[tuple[str, str], dict[str, Any]] = {}


# ── Config helpers ───────────────────────────────────────────────────────────

def _truthy(value: Any) -> bool:
    return value if isinstance(value, bool) else str(value or "").strip().lower() in {"1", "true", "yes", "on"}


def _model_name() -> str:
    default = cfg.get_value("model.default", "")
    if not default:
        model = cfg.get_value("model", "")
        default = model if isinstance(model, str) else ""
    return str(default or "not set")


def _provider_name() -> str:
    return str(cfg.get_value("model.provider", "") or "auto")


def _disabled_toolsets() -> list[str]:
    raw = cfg.get_value("agent.disabled_toolsets", [])
    return [str(x) for x in raw] if isinstance(raw, (list, tuple)) else []


def _html(value: Any) -> str:
    return html.escape(str(value if value is not None else ""))


def _onoff(lang: str, value: Any) -> str:
    return t(lang, "on") if _truthy(value) else t(lang, "off")


def _state_key(platform: str, chat_id: str) -> tuple[str, str]:
    return (str(platform or ""), str(chat_id))


def _provider_label(provider_id: str) -> str:
    if provider_id in providers.KEY_PROVIDERS:
        return str(providers.KEY_PROVIDERS[provider_id].get("label") or provider_id)
    if provider_id in free_models.FREE_PROVIDERS:
        return str(free_models.FREE_PROVIDERS[provider_id].get("label") or provider_id)
    if provider_id.lower().startswith("custom:"):
        entry = providers.find_custom_provider(provider_id)
        return str(entry["name"]) if entry else provider_id
    return {
        "harness-free": "Zuzo Free Plan",
        "openai": "OpenAI",
        "google": "Google Gemini",
    }.get(provider_id, provider_id)


def _back_row(lang: str, tone: str = "glass", data: str = "hx:menu") -> list[dict[str, str]]:
    return [btn(t(lang, "btn_back"), data, tone)]


# ── Views ────────────────────────────────────────────────────────────────────

def _main_reply(lang: str, platform: str) -> PanelReply:
    text = (
        f"<b>{_html(t(lang, 'panel_title'))}</b>\n"
        f"{_html(t(lang, 'panel_subtitle', platform=platform or 'bot'))}\n\n"
        f"🧠 {_html(t(lang, 'status_model', model=_model_name()))}\n"
        f"🔌 {_html(t(lang, 'status_provider', provider=_provider_name()))}\n"
        f"🌐 {_html(t(lang, 'status_lang', lang=LANG_NAMES.get(lang, lang)))}\n"
        f"🛰 {_html(t(lang, 'status_relay', value=t(lang, 'relay_blocked' if relay.relay_blocked() else 'relay_allowed')))}"
    )
    kb = rows(
        [btn(t(lang, "btn_models"), "hx:v:providers", "blue"),
         btn(t(lang, "btn_providers"), "hx:v:providers", "purple")],
        [btn(t(lang, "btn_free"), "hx:v:free", "green"),
         btn(t(lang, "btn_lang"), "hx:v:lang", "ice")],
        [btn(t(lang, "btn_settings"), "hx:v:settings", "yellow"),
         btn(t(lang, "btn_tools"), "hx:v:tools", "orange")],
        [btn(t(lang, "btn_speed"), "hx:v:speed", "ice"),
         btn(t(lang, "btn_status"), "hx:v:status", "green")],
        [btn(t(lang, "btn_help"), "hx:v:help", "glass"),
         btn(t(lang, "btn_refresh"), "hx:menu", "glass")],
        [btn(t(lang, "btn_reset"), "hx:reset", "red")],
    )
    return PanelReply(text, kb)


def _lang_reply(lang: str) -> PanelReply:
    kb = rows(
        [btn(f"{LANG_FLAGS['fa']} {LANG_NAMES['fa']}", "hx:lang:fa", "green"),
         btn(f"{LANG_FLAGS['en']} {LANG_NAMES['en']}", "hx:lang:en", "blue")],
        _back_row(lang),
    )
    return PanelReply(f"<b>{_html(t(lang, 'choose_language'))}</b>", kb)


def _providers_reply(lang: str) -> PanelReply:
    custom = providers.list_custom_providers()
    keyboard: list[list[dict[str, str]]] = []
    row: list[dict[str, str]] = []
    # Zuzo free plan first.
    row.append(btn("Zuzo Free Plan (no key)", "hx:v:free", "green"))
    for provider_id, info in providers.providers_with_keys():
        label = str(info.get("label") or provider_id)
        if providers.key_is_set(provider_id):
            label = "✓ " + label
        row.append(btn(label[:34], f"hx:pr:{provider_id}", str(info.get("tone") or "glass")))
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)
    known_slugs = {providers.custom_slug(pid) for pid in providers.KEY_PROVIDERS}
    for entry in custom:
        if entry["slug"] in known_slugs:
            continue
        keyboard.append([btn(f"🧩 {entry['name']} ({entry['base_url']})", f"hx:pr:{entry['slug'].replace(':', '~')}", "glass")])
    keyboard.append([btn(t(lang, "providers_add"), "hx:prov:add", "green")])
    keyboard.append([btn(t(lang, "providers_free_plans"), "hx:v:freetier", "yellow")])
    keyboard.append(_back_row(lang))
    text = (
        f"<b>{_html(t(lang, 'providers_title'))}</b>\n"
        f"{_html(t(lang, 'providers_subtitle', provider=_provider_name(), model=_model_name()))}"
    )
    return PanelReply(text, keyboard)


def _models_reply(lang: str) -> PanelReply:
    return _providers_reply(lang)


def _freetier_reply(lang: str) -> PanelReply:
    keyboard: list[list[dict[str, str]]] = []
    row: list[dict[str, str]] = []
    for provider_id, info in providers.providers_with_keys():
        if not info.get("free"):
            continue
        label = str(info.get("label") or provider_id)
        if providers.key_is_set(provider_id):
            label = "✓ " + label
        row.append(btn(label[:32], f"hx:pr:{provider_id}", str(info.get("tone") or "green")))
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)
    keyboard.append(_back_row(lang, data="hx:v:providers"))
    text = (
        f"<b>{_html(t(lang, 'freetier_title'))}</b>\n"
        f"{_html(t(lang, 'freetier_subtitle'))}"
    )
    return PanelReply(text, keyboard)


def _custom_provider_page(platform: str, chat_id: str, lang: str, entry: dict[str, Any]) -> PanelReply:
    models = list(entry.get("models") or [])
    provider_key = str(entry["slug"])
    keyboard: list[list[dict[str, str]]] = []
    if models:
        _MODEL_PAGES[_state_key(platform, chat_id)] = (provider_key, models)
        row: list[dict[str, str]] = []
        for idx, model in enumerate(models):
            row.append(btn(model, f"hx:mm:{idx}", "blue" if idx % 2 == 0 else "ice"))
            if len(row) == 2:
                keyboard.append(row)
                row = []
        if row:
            keyboard.append(row)
    key_state = t(lang, "btn_key_set") if entry.get("key_env") else t(lang, "btn_no_key")
    keyboard.append([btn(t(lang, "btn_delete_provider"), f"hx:pdel:{provider_key.replace(':', '~')}", "red")])
    keyboard.append(_back_row(lang, data="hx:v:providers"))
    text = (
        f"<b>{_html(t(lang, 'provider_title', provider=entry['name']))}</b>\n"
        f"{_html(entry['base_url'])}\n"
        f"{_html(t(lang, 'provider_subtitle', key_state=key_state))}"
    )
    if not models:
        text += "\n\n" + _html(t(lang, "wiz_no_models"))
    return PanelReply(text, keyboard)


def _provider_page(platform: str, chat_id: str, lang: str, provider: str) -> PanelReply:
    provider = str(provider or "").strip().replace("~", ":")
    if provider == "harness-free":
        return _free_reply(lang)
    if provider in free_models.FREE_PROVIDERS:
        info = free_models.FREE_PROVIDERS[provider]
        keyboard: list[list[dict[str, str]]] = []
        for idx, (model_id, label) in enumerate(info["models"]):
            keyboard.append([btn(f"{label} ({model_id})", f"hx:fm:{provider}:{idx}", str(info.get("tone", "green")))])
        keyboard.append(_back_row(lang, data="hx:v:providers"))
        text = (
            f"<b>{_html(t(lang, 'provider_title', provider=info['label']))}</b>\n"
            f"{_html(info['base_url'])}"
        )
        return PanelReply(text, keyboard)

    entry = providers.find_custom_provider(provider) if provider.lower().startswith("custom:") else None
    if entry:
        return _custom_provider_page(platform, chat_id, lang, entry)

    info = providers.KEY_PROVIDERS.get(provider)
    if not info:
        reply = _providers_reply(lang)
        reply.toast = t(lang, "unknown")
        return reply
    models = list(info.get("models") or [])
    keyboard = []
    if models:
        _MODEL_PAGES[_state_key(platform, chat_id)] = (provider, models)
        row: list[dict[str, str]] = []
        for idx, model in enumerate(models):
            row.append(btn(model, f"hx:mm:{idx}", "blue" if idx % 2 == 0 else "ice"))
            if len(row) == 2:
                keyboard.append(row)
                row = []
        if row:
            keyboard.append(row)
    key_state = t(lang, "btn_key_set") if providers.key_is_set(provider) else t(lang, "btn_no_key")
    keyboard.append([btn(t(lang, "btn_set_key"), f"hx:pk:{provider}", "yellow")])
    if providers.key_is_set(provider) and models:
        keyboard.append([btn(t(lang, "btn_models") + " → " + models[0], f"hx:pu:{provider}", "green")])
    keyboard.append(_back_row(lang, data="hx:v:providers"))
    text = (
        f"<b>{_html(t(lang, 'provider_title', provider=info.get('label', provider)))}</b>\n"
        f"{_html(t(lang, 'provider_subtitle', key_state=key_state))}"
    )
    signup = str(info.get("signup") or "")
    if signup and not providers.key_is_set(provider):
        text += "\n" + _html(t(lang, "key_optional_hint", signup=signup))
    return PanelReply(text, keyboard)


def _free_reply(lang: str) -> PanelReply:
    keyboard: list[list[dict[str, str]]] = []
    for key, info in free_models.FREE_PROVIDERS.items():
        for idx, (_model_id, label) in enumerate(info["models"]):
            keyboard.append([btn(f"{label} · {info['label']}", f"hx:fm:{key}:{idx}", str(info.get("tone", "green")))])
    keyboard.append([btn(t(lang, "providers_free_plans"), "hx:v:freetier", "yellow")])
    keyboard.append(_back_row(lang))
    text = (
        f"<b>{_html(t(lang, 'free_title'))}</b>\n"
        f"{_html(t(lang, 'free_subtitle'))}"
    )
    return PanelReply(text, keyboard)


def _settings_reply(lang: str) -> PanelReply:
    stream = _onoff(lang, cfg.get_value("display.streaming", False))
    fast = _onoff(lang, str(cfg.get_value("agent.service_tier", "")).lower() == "fast")
    relay_value = t(lang, "relay_allowed" if not relay.relay_blocked() else "relay_blocked")
    text = (
        f"<b>{_html(t(lang, 'settings_title'))}</b>\n"
        f"{_html(t(lang, 'settings_subtitle'))}\n\n"
        f"🟩 {_html(t(lang, 'toggle_streaming'))}: <b>{_html(stream)}</b>\n"
        f"🧊 {_html(t(lang, 'toggle_fast'))}: <b>{_html(fast)}</b>\n"
        f"🛰 {_html(t(lang, 'toggle_relay'))}: <b>{_html(relay_value)}</b>"
    )
    kb = rows(
        [btn(t(lang, "toggle_streaming"), "hx:tg:stream", "green")],
        [btn(t(lang, "toggle_fast"), "hx:tg:fast", "ice")],
        [btn(t(lang, "toggle_relay"), "hx:tg:relay", "purple")],
        _back_row(lang),
    )
    return PanelReply(text, kb)


def _tools_reply(lang: str) -> PanelReply:
    disabled = _disabled_toolsets()
    shown = ", ".join(disabled) if disabled else "—"
    text = (
        f"<b>{_html(t(lang, 'tools_title'))}</b>\n"
        f"{_html(t(lang, 'tools_subtitle', disabled=shown))}"
    )
    kb = rows(
        [btn(t(lang, "toggle_tools_all"), "hx:tg:tools_all", "green")],
        [btn(t(lang, "toggle_tools_off"), "hx:tg:tools_off", "orange")],
        _back_row(lang),
    )
    return PanelReply(text, kb)


def _speed_reply(lang: str) -> PanelReply:
    tier = str(cfg.get_value("agent.service_tier", "") or "normal")
    text = f"<b>{_html(t(lang, 'speed_title'))}</b>\n{_html(t(lang, 'speed_subtitle', speed=tier))}"
    kb = rows(
        [btn(t(lang, "speed_boost"), "hx:spd:fast", "green"),
         btn(t(lang, "speed_normal"), "hx:spd:normal", "blue")],
        [btn(t(lang, "toggle_streaming"), "hx:tg:stream", "green")],
        _back_row(lang),
    )
    return PanelReply(text, kb)


def _status_reply(lang: str) -> PanelReply:
    disabled = _disabled_toolsets()
    try:
        from providers import get_provider_profile
        free_present = get_provider_profile("harness-free") is not None
    except Exception:
        free_present = True
    lines = [
        f"<b>{_html(t(lang, 'status_title'))}</b>",
        "🪟 " + _html(BRAND),
        "🧠 " + _html(t(lang, "status_model", model=_model_name())),
        "🔌 " + _html(t(lang, "status_provider", provider=_provider_name())),
        "🌐 " + _html(t(lang, "status_lang", lang=LANG_NAMES.get(lang, lang))),
        "📡 " + _html(t(lang, "status_stream", value=_onoff(lang, cfg.get_value("display.streaming", False)))),
        "🧊 " + _html(t(lang, "status_fast", value=_onoff(lang, str(cfg.get_value("agent.service_tier", "")).lower() == "fast"))),
        "🛰 " + _html(t(lang, "status_relay", value=t(lang, "relay_blocked" if relay.relay_blocked() else "relay_allowed"))),
        "🧰 " + _html(t(lang, "status_disabled_tools", value=", ".join(disabled) if disabled else "—")),
        "🆓 " + _html(t(lang, "status_free", value=t(lang, "on") if free_present else t(lang, "off"))),
        "🧩 " + _html(t(lang, "providers_custom")) + ": " + _html(str(len(providers.list_custom_providers()))),
    ]
    return PanelReply("\n".join(lines), rows([btn(t(lang, "btn_refresh"), "hx:v:status", "green")], _back_row(lang)))


def _help_reply(lang: str) -> PanelReply:
    text = f"<b>{_html(t(lang, 'help_title'))}</b>\n\n{_html(t(lang, 'help_text'))}"
    return PanelReply(text, rows(_back_row(lang)))


# ── Wizards ──────────────────────────────────────────────────────────────────

def _wizard_cancel_row(lang: str) -> list[list[dict[str, str]]]:
    return rows([btn(t(lang, "btn_close"), "hx:wiz:cancel", "red")])


def _custom_prompt(lang: str, state: dict[str, Any]) -> str:
    step = state.get("step", "name")
    data = state.get("data", {})
    name = str(data.get("name") or "")
    if step == "url":
        return t(lang, "wiz_url", name=name)
    if step == "key":
        return t(lang, "wiz_key", name=name)
    if step == "models":
        return t(lang, "wiz_models", name=name)
    if step == "api_mode":
        text = t(lang, "wiz_api_mode", name=name)
        note = str(data.get("detected_note") or "")
        return f"{note}\n\n{text}" if note else text
    if step == "headers":
        return t(lang, "wiz_headers", name=name)
    if step == "context":
        return t(lang, "wiz_context", name=name)
    return t(lang, "wiz_name")


def _wizard_reply(lang: str, state: dict[str, Any], text: str | None = None) -> PanelReply:
    body = text if text is not None else _custom_prompt(lang, state)
    return PanelReply(_html(body), _wizard_cancel_row(lang))


def _finish_custom_wizard(platform: str, chat_id: str, lang: str, state: dict[str, Any]) -> PanelReply:
    data = state.get("data", {})
    name = str(data.get("name") or "").strip()
    base_url = str(data.get("base_url") or "").strip()
    api_key = str(data.get("api_key") or "").strip()
    models = [str(m).strip() for m in (data.get("models") or []) if str(m).strip()]
    row = providers.save_custom_provider(
        name=name,
        base_url=base_url,
        api_key=api_key,
        models=models,
        api_mode=str(data.get("api_mode") or ""),
        extra_headers=dict(data.get("extra_headers") or {}),
        context_length=data.get("context_length"),
        discover_models=data.get("discover_models"),
    )
    _STATES.pop(_state_key(platform, chat_id), None)
    slug = row["slug"]
    if models:
        chosen = models[0]
        ok, err = providers.activate_model(slug, chosen)
        reply = _provider_page(platform, chat_id, lang, slug)
        if ok:
            reply.toast = t(lang, "wiz_saved_active", name=name, model=chosen)[:190]
        else:
            reply.toast = t(lang, "error", error=err or "activation failed")[:190]
        return reply
    reply = _provider_page(platform, chat_id, lang, slug)
    reply.toast = t(lang, "wiz_saved", name=name, base=base_url)[:190]
    return reply


async def _advance_wizard(platform: str, chat_id: str, lang: str, state: dict[str, Any], raw: str) -> PanelReply:
    value = str(raw or "").strip()
    flow = state.get("flow")
    if flow == "api_key":
        provider_id = str(state.get("provider") or "")
        if providers.is_skip(value):
            _STATES.pop(_state_key(platform, chat_id), None)
            reply = _provider_page(platform, chat_id, lang, provider_id)
            reply.toast = t(lang, "wiz_cancelled")
            return reply
        ok, env_name = providers.save_api_key(provider_id, value)
        _STATES.pop(_state_key(platform, chat_id), None)
        if not ok:
            reply = _provider_page(platform, chat_id, lang, provider_id)
            reply.toast = t(lang, "error", error="could not save key")[:190]
            return reply
        reply = _provider_page(platform, chat_id, lang, provider_id)
        reply.toast = t(lang, "provider_key_saved", provider=_provider_label(provider_id))[:190]
        return reply

    data = state.setdefault("data", {})
    step = str(state.get("step") or "name")
    if step == "name":
        if not value or providers.is_skip(value):
            return _wizard_reply(lang, state, t(lang, "wiz_invalid_name"))
        data["name"] = value[:64]
        state["step"] = "url"
        return _wizard_reply(lang, state)
    if step == "url":
        if not value.lower().startswith(("http://", "https://")):
            return _wizard_reply(lang, state, t(lang, "wiz_invalid_url"))
        url = value.rstrip("/")
        lower = url.lower()
        if any(h in lower for h in ("localhost", "127.0.0.1", "0.0.0.0")) and not lower.rsplit("/", 1)[-1] == "v1":
            path_after_host = url.split("://", 1)[1]
            if "/" not in path_after_host:
                url = url + "/v1"
        data["base_url"] = url
        state["step"] = "key"
        return _wizard_reply(lang, state)
    if step == "key":
        data["api_key"] = "" if providers.is_skip(value) else value
        state["step"] = "models"
        return _wizard_reply(lang, state)
    if step == "models":
        if providers.is_skip(value):
            discovered = await providers.discover_models(data.get("base_url", ""), data.get("api_key", ""))
            data["models"] = discovered
            data["discover_models"] = True
            if discovered:
                data["detected_note"] = t(lang, "wiz_detected", models=", ".join(discovered[:8]))
        else:
            parts = [part.strip() for part in value.replace("\n", ",").split(",") if part.strip()]
            data["models"] = parts
            data["detected_note"] = ""
        state["step"] = "api_mode"
        return _wizard_reply(lang, state)
    if step == "api_mode":
        raw_mode = value.lower()
        if providers.is_skip(raw_mode) or raw_mode == "auto":
            data["api_mode"] = ""
        elif raw_mode in {"chat", "chat_completions", "chat-completions", "completions"}:
            data["api_mode"] = "chat_completions"
        elif raw_mode in {"responses", "codex", "codex_responses", "response"}:
            data["api_mode"] = "codex_responses"
        elif raw_mode in {"anthropic", "messages", "anthropic_messages"}:
            data["api_mode"] = "anthropic_messages"
        else:
            return _wizard_reply(lang, state, t(lang, "wiz_invalid_api_mode"))
        state["step"] = "headers"
        return _wizard_reply(lang, state)
    if step == "headers":
        if providers.is_skip(value):
            data["extra_headers"] = {}
        else:
            parsed, err = providers.parse_extra_headers(value)
            if parsed is None:
                return _wizard_reply(lang, state, t(lang, "wiz_invalid_headers", error=err or "parse error"))
            data["extra_headers"] = parsed
        state["step"] = "context"
        return _wizard_reply(lang, state)
    if step == "context":
        if providers.is_skip(value):
            data["context_length"] = None
        else:
            parsed_len = providers.parse_context_length(value)
            if not parsed_len:
                return _wizard_reply(lang, state, t(lang, "wiz_invalid_context"))
            data["context_length"] = parsed_len
        return _finish_custom_wizard(platform, chat_id, lang, state)
    return _wizard_reply(lang, state)


# ── Callback routing ─────────────────────────────────────────────────────────

async def handle_callback(platform: str, chat_id: str, user_id: Any, data: str) -> PanelReply:
    """Handle an ``hx:`` button tap from any bot platform."""
    lang = get_lang()
    try:
        parts = (data or "").split(":")
        action = parts[1] if len(parts) > 1 else "menu"
        arg1 = parts[2] if len(parts) > 2 else ""
        arg2 = parts[3] if len(parts) > 3 else ""
        if action == "menu":
            return _main_reply(lang, platform)
        if action == "v":
            if arg1 == "lang":
                return _lang_reply(lang)
            if arg1 in ("models", "providers", "prov"):
                return _providers_reply(lang)
            if arg1 == "freetier":
                return _freetier_reply(lang)
            if arg1 == "free":
                return _free_reply(lang)
            if arg1 == "settings":
                return _settings_reply(lang)
            if arg1 == "tools":
                return _tools_reply(lang)
            if arg1 == "speed":
                return _speed_reply(lang)
            if arg1 == "status":
                return _status_reply(lang)
            if arg1 == "help":
                return _help_reply(lang)
            return _main_reply(lang, platform)
        if action == "lang":
            new_lang = normalize_lang(arg1)
            set_lang(new_lang)
            relay.reset_cache()
            reply = _lang_reply(new_lang)
            reply.toast = t(new_lang, "language_set")
            return reply
        if action == "pr":
            return _provider_page(platform, chat_id, lang, arg1 or free_models.FREE_DEFAULT_PROVIDER)
        if action == "mm":
            page = _MODEL_PAGES.get(_state_key(platform, chat_id))
            if not page:
                reply = _providers_reply(lang)
                reply.toast = t(lang, "unknown")
                return reply
            provider_key, models = page
            try:
                model = models[int(arg1)]
            except (ValueError, IndexError):
                reply = _provider_page(platform, chat_id, lang, provider_key)
                reply.toast = t(lang, "unknown")
                return reply
            ok, err = providers.activate_model(provider_key, model)
            return _after_activation(platform, chat_id, lang, provider_key, model, ok, err)
        if action == "pu":
            provider_key = arg1 or free_models.FREE_DEFAULT_PROVIDER
            ok, err = providers.activate_model(provider_key, "")
            default_model = ""
            info = providers.KEY_PROVIDERS.get(provider_key)
            if info and info.get("models"):
                default_model = str(info["models"][0])
            return _after_activation(platform, chat_id, lang, provider_key, default_model, ok, err)
        if action == "fm":
            info = free_models.FREE_PROVIDERS.get(arg1 or free_models.FREE_DEFAULT_PROVIDER)
            if not info:
                reply = _free_reply(lang)
                reply.toast = t(lang, "unknown")
                return reply
            try:
                model, _label = info["models"][int(arg2)]
            except (ValueError, IndexError):
                reply = _free_reply(lang)
                reply.toast = t(lang, "unknown")
                return reply
            if model == "__auto__":
                discovered = await providers.discover_models(info["base_url"])
                if not discovered:
                    reply = _free_reply(lang)
                    reply.toast = t(lang, "wiz_local_unreachable")[:190]
                    return reply
                model = discovered[0]
            ok, err = providers.activate_model(arg1 or free_models.FREE_DEFAULT_PROVIDER, model)
            reply = _main_reply(lang, platform)
            reply.toast = (t(lang, "free_set", model=model, base=info["base_url"])[:190]
                           if ok else t(lang, "error", error=err or "write failed"))
            return reply
        if action == "pk":
            provider_id = arg1 or ""
            info = providers.KEY_PROVIDERS.get(provider_id)
            if not info:
                reply = _providers_reply(lang)
                reply.toast = t(lang, "unknown")
                return reply
            _STATES[_state_key(platform, chat_id)] = {"flow": "api_key", "provider": provider_id}
            prompt = t(lang, "provider_key_prompt", provider=info.get("label", provider_id))
            signup = str(info.get("signup") or "")
            if signup:
                prompt += "\n" + t(lang, "key_optional_hint", signup=signup)
            return PanelReply(_html(prompt), _wizard_cancel_row(lang))
        if action == "prov":
            if arg1 == "add" or not arg1:
                state = {"flow": "custom", "step": "name", "data": {}}
                _STATES[_state_key(platform, chat_id)] = state
                return _wizard_reply(lang, state)
        if action == "pdel":
            ok, removed = providers.delete_custom_provider(arg1.replace("~", ":"))
            reply = _providers_reply(lang)
            reply.toast = (t(lang, "provider_deleted", name=removed) if ok else t(lang, "unknown"))[:190]
            return reply
        if action == "wiz":
            if arg1 == "cancel":
                _STATES.pop(_state_key(platform, chat_id), None)
                reply = _providers_reply(lang)
                reply.toast = t(lang, "wiz_cancelled")
                return reply
        if action == "tg":
            return _toggle_setting(lang, platform, arg1)
        if action == "spd":
            tier = "fast" if arg1 == "fast" else ""
            ok = cfg.set_values({"agent.service_tier": tier})
            reply = _speed_reply(lang)
            reply.toast = t(lang, "saved") if ok else t(lang, "error", error="write failed")
            return reply
        if action == "reset":
            ok = _apply_defaults()
            reply = _main_reply(lang, platform)
            reply.toast = t(lang, "reset_done") if ok else t(lang, "error", error="write failed")
            return reply
        reply = _main_reply(lang, platform)
        reply.toast = t(lang, "unknown")
        return reply
    except Exception as exc:
        logger.debug("Panel callback failed for %r", data, exc_info=True)
        return PanelReply(_html(t(lang, "error", error=str(exc))), None)


def _after_activation(platform: str, chat_id: str, lang: str, provider_key: str, model: str,
                      ok: bool, err: str) -> PanelReply:
    if ok:
        reply = _providers_reply(lang)
        reply.toast = t(lang, "model_set", provider=_provider_label(provider_key), model=model)[:190]
        return reply
    if err == "key_missing":
        reply = _provider_page(platform, chat_id, lang, provider_key)
        reply.toast = t(lang, "key_missing", provider=_provider_label(provider_key))[:190]
        return reply
    reply = _providers_reply(lang) if not provider_key else _provider_page(platform, chat_id, lang, provider_key)
    reply.toast = t(lang, "error", error=err or "failed")[:190]
    return reply


def _toggle_setting(lang: str, platform: str, key: str) -> PanelReply:
    if key == "stream":
        current = _truthy(cfg.get_value("display.streaming", False))
        ok = cfg.set_values({"display.streaming": not current})
        reply = _settings_reply(lang)
    elif key == "fast":
        current = str(cfg.get_value("agent.service_tier", "") or "").lower() == "fast"
        ok = cfg.set_values({"agent.service_tier": "" if current else "fast"})
        reply = _settings_reply(lang)
    elif key == "relay":
        current = _truthy(cfg.get_value("harness.allow_relay", False))
        ok = cfg.set_values({"harness.allow_relay": not current})
        relay.reset_cache()
        reply = _settings_reply(lang)
    elif key == "tools_all":
        ok = cfg.set_values({"agent.disabled_toolsets": []})
        reply = _tools_reply(lang)
    elif key == "tools_off":
        disabled = _disabled_toolsets()
        if "browser" not in disabled:
            disabled.append("browser")
        if "delegate" not in disabled:
            disabled.append("delegate")
        ok = cfg.set_values({"agent.disabled_toolsets": disabled})
        reply = _tools_reply(lang)
    else:
        reply = _settings_reply(lang)
        reply.toast = t(lang, "unknown")
        return reply
    reply.toast = t(lang, "saved") if ok else t(lang, "error", error="write failed")
    return reply


def _apply_defaults() -> bool:
    ok = cfg.set_values({
        "display.streaming": True,
        "agent.service_tier": "fast",
        "harness.allow_relay": False,
        "agent.disabled_toolsets": [],
    })
    relay.reset_cache()
    return ok


# ── Text command routing ─────────────────────────────────────────────────────

def is_panel_command(text: str, platform: str = "", chat_id: Any = "") -> bool:
    if _state_key(platform, chat_id) in _STATES:
        return True
    raw = (text or "").strip()
    if not raw:
        return False
    first = raw.split()[0]
    if first.startswith("/"):
        cmd = first.split("@", 1)[0].lower()
        return cmd in _PANEL_COMMANDS or cmd in TOOL_COMMANDS
    token = raw.lower()
    return token in _PERSIAN_COMMANDS


def _resolve_command(raw: str) -> tuple[str, str]:
    raw = raw.strip()
    first, _, rest = raw.partition(" ")
    first = first.split("@", 1)[0].lower()
    if first in _PERSIAN_COMMANDS:
        mapped = _PERSIAN_COMMANDS[first]
        return mapped, rest.strip()
    return first, rest.strip()


async def handle_text(platform: str, chat_id: str, user_id: Any, text: str) -> PanelReply | None:
    """Handle panel commands and active wizard answers. Returns None for a normal agent turn."""
    raw = (text or "").strip()
    if not raw:
        return None
    lang = get_lang()
    cmd, args = _resolve_command(raw)
    state_key = _state_key(platform, chat_id)
    state = _STATES.get(state_key)
    if state is not None:
        if cmd == "/cancel":
            _STATES.pop(state_key, None)
            reply = _providers_reply(lang)
            reply.toast = t(lang, "wiz_cancelled")
            return reply
        if cmd in _PANEL_COMMANDS or cmd in TOOL_COMMANDS:
            _STATES.pop(state_key, None)
        else:
            return await _advance_wizard(platform, chat_id, lang, state, raw)
    if cmd in TOOL_COMMANDS:
        kind = TOOL_COMMANDS[cmd]
        if not args:
            return PanelReply(_html(t(lang, "tool_usage", cmd=cmd)))
        result = await free_models.run_tool(kind, args)
        if not result.ok:
            return PanelReply("<b>⚠ " + _html(t(lang, "error", error=result.error or "failed")) + "</b>")
        footer = t(lang, "tool_engine", engine=result.engine)
        body = result.text
        if len(body) > 3500:
            body = body[:3500] + "\n…"
        return PanelReply(
            f"<pre>{_html(body)}</pre>\n<i>{_html(footer)}</i>",
            rows([btn(t(lang, "btn_refresh"), "hx:menu", "glass")], _back_row(lang)),
        )
    if cmd in ("/panel", "/menu", "/hpanel", "/harness", "/start"):
        return _main_reply(lang, platform)
    if cmd == "/settings":
        return _settings_reply(lang)
    if cmd in ("/lang", "/language"):
        if args:
            new_lang = normalize_lang(args.split()[0])
            set_lang(new_lang)
            reply = _lang_reply(new_lang)
            reply.toast = t(new_lang, "language_set")
            return reply
        return _lang_reply(lang)
    if cmd in ("/models", "/providers", "/provider", "/addprovider", "/add"):
        return _providers_reply(lang)
    if cmd == "/freetier":
        return _freetier_reply(lang)
    if cmd == "/free":
        return _free_reply(lang)
    if cmd == "/cancel":
        return _main_reply(lang, platform)
    if cmd == "/hstatus":
        return _status_reply(lang)
    if cmd == "/help":
        return _help_reply(lang)
    if cmd == "/reset":
        ok = _apply_defaults()
        reply = _main_reply(lang, platform)
        reply.toast = t(lang, "reset_done") if ok else t(lang, "error", error="write failed")
        return reply
    return None
