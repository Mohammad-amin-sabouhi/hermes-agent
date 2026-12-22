"""Harness Agent bot control panel (Telegram + Bale).

Every view returns a :class:`PanelReply` with HTML text and a colored inline
keyboard. The panel can configure language, main model, keyless free models,
settings, tools, speed and shows live status. Normal chat still goes to the
agent; only panel commands and ``hx:`` button taps are handled here.
"""

from __future__ import annotations

import html
import logging
import re
from dataclasses import dataclass
from typing import Any

from harness import BRAND, config_bridge as cfg, free_models, relay
from harness.i18n import LANG_FLAGS, LANG_NAMES, LANGS, get_lang, normalize_lang, set_lang, t
from harness.keyboards import btn, rows

logger = logging.getLogger(__name__)


@dataclass
class PanelReply:
    text: str
    keyboard: list[list[dict[str, str]]] | None = None
    toast: str | None = None
    alert: bool = False
    parse_mode: str = "HTML"


# Static, curated model lists for the picker (kept short so buttons fit).
PROVIDER_MODELS: dict[str, list[str]] = {
    "harness-free": free_models.model_ids(),
    "pollinations": [m for m, _ in free_models.FREE_PROVIDERS["pollinations"]["models"]],
    "ollama": [m for m, _ in free_models.FREE_PROVIDERS["ollama"]["models"]],
    "lmstudio": [m for m, _ in free_models.FREE_PROVIDERS["lmstudio"]["models"]],
    "openai": ["gpt-4.1-mini", "gpt-4.1", "gpt-4o-mini", "o4-mini"],
    "anthropic": ["claude-sonnet-4-5", "claude-haiku-4-5", "claude-opus-4-1"],
    "google": ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"],
    "deepseek": ["deepseek-chat", "deepseek-reasoner"],
    "groq": ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "mixtral-8x7b-32768"],
    "openrouter": [
        "openrouter/auto",
        "deepseek/deepseek-chat-v3-0324:free",
        "meta-llama/llama-3.3-70b-instruct:free",
        "qwen/qwen-2.5-72b-instruct:free",
    ],
    "mistral": ["mistral-small-latest", "mistral-large-latest", "codestral-latest"],
    "xai": ["grok-4-fast", "grok-3-mini"],
    "nous": ["hermes-3-405b", "hermes-3-70b"],
}

PANEL_PROVIDERS: list[tuple[str, str, str]] = [
    ("harness-free", "Zuzo Free Plan (no key)", "green"),
    ("openrouter", "OpenRouter", "purple"),
    ("openai", "OpenAI", "blue"),
    ("anthropic", "Anthropic", "orange"),
    ("google", "Google Gemini", "ice"),
    ("deepseek", "DeepSeek", "blue"),
    ("groq", "Groq", "yellow"),
    ("mistral", "Mistral", "orange"),
    ("xai", "xAI Grok", "black"),
    ("ollama", "Ollama (local)", "blue"),
    ("lmstudio", "LM Studio (local)", "purple"),
    ("custom", "Custom endpoint", "glass"),
    ("nous", "Nous Portal (relay)", "red"),
]

_PERSIAN_COMMANDS = {
    "پنل": "/panel",
    "منو": "/panel",
    "تنظیمات": "/settings",
    "زبان": "/lang",
    "مدل‌ها": "/models",
    "مدل ها": "/models",
    "رایگان": "/free",
    "وضعیت": "/hstatus",
    "راهنما": "/help",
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
    "/free", "/models", "/hstatus", "/help", "/harness", "/reset",
}

# Per-(platform, chat) model page state: (provider, [models]).
_MODEL_PAGES: dict[tuple[str, str], tuple[str, list[str]]] = {}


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


def _known_providers() -> list[tuple[str, str, str]]:
    items = list(PANEL_PROVIDERS)
    known = {name for name, _label, _tone in items}
    try:
        from providers import list_providers
        for profile in list_providers():
            name = getattr(profile, "name", "")
            if not name or name in known or getattr(profile, "hidden", False):
                continue
            label = getattr(profile, "display_name", "") or name
            items.insert(-2, (name, label[:24], "glass"))
            known.add(name)
    except Exception:
        pass
    return items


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
        [btn(t(lang, "btn_models"), "hx:v:models", "blue"),
         btn(t(lang, "btn_free"), "hx:v:free", "green")],
        [btn(t(lang, "btn_lang"), "hx:v:lang", "purple"),
         btn(t(lang, "btn_settings"), "hx:v:settings", "yellow")],
        [btn(t(lang, "btn_tools"), "hx:v:tools", "orange"),
         btn(t(lang, "btn_speed"), "hx:v:speed", "ice")],
        [btn(t(lang, "btn_status"), "hx:v:status", "green"),
         btn(t(lang, "btn_help"), "hx:v:help", "glass")],
        [btn(t(lang, "btn_reset"), "hx:reset", "red"),
         btn(t(lang, "btn_refresh"), "hx:menu", "glass")],
    )
    return PanelReply(text, kb)


def _back_row(lang: str, tone: str = "glass") -> list[dict[str, str]]:
    return [btn(t(lang, "btn_back"), "hx:menu", tone)]


def _lang_reply(lang: str) -> PanelReply:
    kb = rows(
        [btn(f"{LANG_FLAGS['fa']} {LANG_NAMES['fa']}", "hx:lang:fa", "green"),
         btn(f"{LANG_FLAGS['en']} {LANG_NAMES['en']}", "hx:lang:en", "blue")],
        _back_row(lang),
    )
    return PanelReply(f"<b>{_html(t(lang, 'choose_language'))}</b>", kb)


def _models_reply(lang: str) -> PanelReply:
    providers = _known_providers()
    keyboard: list[list[dict[str, str]]] = []
    row: list[dict[str, str]] = []
    for name, label, tone in providers:
        row.append(btn(label, f"hx:pr:{name}", tone))
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)
    keyboard.append(_back_row(lang))
    text = (
        f"<b>{_html(t(lang, 'choose_provider'))}</b>\n"
        f"🧠 {_html(t(lang, 'status_model', model=_model_name()))} "
        f"({_html(_provider_name())})"
    )
    return PanelReply(text, keyboard)


def _provider_page(platform: str, chat_id: str, lang: str, provider: str) -> PanelReply:
    models = PROVIDER_MODELS.get(provider)
    if provider == "pollinations":
        models = PROVIDER_MODELS["pollinations"]
    if not models:
        _MODEL_PAGES.pop((platform, chat_id), None)
        warning = ""
        if provider == "nous" and relay.relay_blocked():
            warning = "\n🛰 " + _html(t(lang, "relay_blocked"))
        kb = rows(
            [btn(t(lang, "btn_models") + " (" + provider + ")", f"hx:pu:{provider}", "green")],
            _back_row(lang),
        )
        return PanelReply(
            f"<b>{_html(t(lang, 'choose_model', provider=provider))}</b>{warning}\n"
            "No preset models. Tap below to use this provider with its default model.", kb)
    _MODEL_PAGES[(platform, chat_id)] = (provider, models)
    keyboard: list[list[dict[str, str]]] = []
    row: list[dict[str, str]] = []
    for idx, model in enumerate(models):
        row.append(btn(model, f"hx:mm:{idx}", "blue" if idx % 2 == 0 else "ice"))
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)
    keyboard.append(_back_row(lang))
    return PanelReply(f"<b>{_html(t(lang, 'choose_model', provider=provider))}</b>", keyboard)


def _free_reply(lang: str) -> PanelReply:
    keyboard: list[list[dict[str, str]]] = []
    for key, info in free_models.FREE_PROVIDERS.items():
        for idx, (_model_id, label) in enumerate(info["models"]):
            keyboard.append([btn(f"{label} · {info['label']}", f"hx:fm:{key}:{idx}", info.get("tone", "green"))])
    keyboard.append(_back_row(lang))
    text = (
        f"<b>{_html(t(lang, 'free_title'))}</b>\n"
        f"{_html(t(lang, 'free_subtitle'))}\n\n"
        f"{_html(t(lang, 'free_tools'))}"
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
        free_present = False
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
    ]
    return PanelReply("\n".join(lines), rows([btn(t(lang, "btn_refresh"), "hx:v:status", "green")], _back_row(lang)))


def _help_reply(lang: str) -> PanelReply:
    text = f"<b>{_html(t(lang, 'help_title'))}</b>\n\n{_html(t(lang, 'help_text'))}"
    return PanelReply(text, rows(_back_row(lang)))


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
            if arg1 == "models":
                return _models_reply(lang)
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
            return _provider_page(platform, chat_id, lang, arg1 or "harness-free")
        if action == "mm":
            page = _MODEL_PAGES.get((platform, chat_id))
            if not page:
                reply = _models_reply(lang)
                reply.toast = t(lang, "unknown")
                return reply
            provider, models = page
            try:
                model = models[int(arg1)]
            except (ValueError, IndexError):
                reply = _provider_page(platform, chat_id, lang, provider)
                reply.toast = t(lang, "unknown")
                return reply
            cfg.unset_values(["model.base_url"])
            ok = cfg.set_values({"model.provider": provider, "model.default": model})
            reply = _main_reply(lang, platform)
            reply.toast = t(lang, "model_set", provider=provider, model=model) if ok else t(lang, "error", error="write failed")
            return reply
        if action == "pu":
            provider = arg1 or "harness-free"
            cfg.unset_values(["model.base_url"])
            ok = cfg.set_values({"model.provider": provider})
            reply = _main_reply(lang, platform)
            reply.toast = t(lang, "provider_set", provider=provider) if ok else t(lang, "error", error="write failed")
            return reply
        if action == "fm":
            info = free_models.resolve_provider(arg1 or "pollinations")
            try:
                model, _label = info["models"][int(arg2)]
            except (ValueError, IndexError):
                reply = _free_reply(lang)
                reply.toast = t(lang, "unknown")
                return reply
            ok = cfg.set_values({
                "model.provider": "harness-free",
                "model.default": model,
                "model.base_url": info["base_url"],
            })
            reply = _main_reply(lang, platform)
            reply.toast = (t(lang, "free_set", model=model, base=info["base_url"])[:190]
                           if ok else t(lang, "error", error="write failed"))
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

def is_panel_command(text: str) -> bool:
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
    """Handle panel commands. Returns None when the text is a normal agent turn."""
    raw = (text or "").strip()
    if not raw:
        return None
    lang = get_lang()
    cmd, args = _resolve_command(raw)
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
    if cmd == "/models":
        return _models_reply(lang)
    if cmd == "/free":
        return _free_reply(lang)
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
