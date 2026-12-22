"""Bot UI translations for Harness Agent (Persian + English).

The bot language is stored under ``harness.bot_language`` in ``config.yaml``
so it never changes the CLI language (the CLI stays English-only).
"""

from __future__ import annotations

from harness import DEFAULT_BOT_LANGUAGE

LANGS: tuple[str, ...] = ("fa", "en")
LANG_NAMES = {"fa": "فارسی", "en": "English"}
LANG_FLAGS = {"fa": "🇮🇷", "en": "🇬🇧"}

_MESSAGES: dict[str, dict[str, str]] = {
    "en": {
        "brand": "Harness Agent",
        "panel_title": "🪟 Harness Agent — Control Panel",
        "panel_subtitle": "Full control from {platform}. Pick an option:",
        "btn_models": "Models",
        "btn_free": "Free Models",
        "btn_lang": "Language",
        "btn_settings": "Settings",
        "btn_tools": "Tools",
        "btn_speed": "Speed",
        "btn_status": "Status",
        "btn_help": "Help",
        "btn_reset": "Reset defaults",
        "btn_refresh": "Refresh",
        "btn_back": "Back",
        "btn_close": "Close",
        "choose_language": "🌐 Choose bot language:",
        "language_set": "Language set to English.",
        "choose_provider": "🧠 Choose a model provider:",
        "choose_model": "Choose a model for {provider}:",
        "model_set": "Model set: {provider} / {model}",
        "provider_set": "Provider set: {provider}",
        "free_title": "🆓 Zuzo free plan — free models (no API key needed)",
        "free_subtitle": "Tap a model to use it as the main model. Free endpoints: Pollinations and local Ollama / LM Studio.",
        "free_set": "Free model active: {model} ({base})",
        "free_tools": "Quick text tools (keyless): /clean <text> — /edit <text> — /sort <text> — /summary <text> — /translate <text>",
        "settings_title": "⚙️ Settings",
        "settings_subtitle": "Tap to toggle. Changes apply to new turns and restart-safe config.",
        "toggle_streaming": "Streaming replies",
        "toggle_fast": "Fast mode (service_tier)",
        "toggle_relay": "Allow relay servers",
        "toggle_tools_all": "Enable all tools",
        "toggle_tools_off": "Disable extra tools",
        "tools_title": "🧰 Tools",
        "tools_subtitle": "Tools available to the agent. Disabled toolsets: {disabled}",
        "speed_title": "⚡ Speed",
        "speed_subtitle": "Current speed profile: {speed}. Fast mode forces priority tiers on providers that support it.",
        "speed_boost": "Boost speed now",
        "speed_normal": "Normal speed",
        "status_title": "📊 Status",
        "status_model": "Model: {model}",
        "status_provider": "Provider: {provider}",
        "status_lang": "Bot language: {lang}",
        "status_stream": "Streaming: {value}",
        "status_fast": "Fast mode: {value}",
        "status_relay": "Relay connections: {value}",
        "status_disabled_tools": "Disabled toolsets: {value}",
        "status_free": "Keyless free provider: {value}",
        "relay_blocked": "Blocked (custom build)",
        "relay_allowed": "Allowed",
        "on": "On",
        "off": "Off",
        "saved": "Saved.",
        "reset_done": "Defaults restored: streaming on, fast mode on, relay blocked.",
        "help_title": "❔ Harness Agent bot",
        "help_text": "Use the buttons or these commands:\n/panel — open this panel\n/lang — language (فارسی / English)\n/models — pick a model\n/free — keyless free models\n/clean <text> — clean text\n/edit <text> — edit text\n/sort <text> — sort lines\n/summary <text> — summarize\n/translate <text> — translate to English\n/hstatus — agent status\nYour normal messages go to the agent.",
        "unknown": "Unknown action.",
        "error": "Could not complete that: {error}",
        "tool_usage": "Usage: {cmd} <text>",
        "tool_thinking": "Working on it with a fast free model...",
        "tool_engine": "engine: {engine}",
        "cmd_menu": ["panel", "menu", "harness", "hpanel"],
    },
    "fa": {
        "brand": "هارنس ایجنت",
        "panel_title": "🪟 هارنس ایجنت — پنل کنترل",
        "panel_subtitle": "کنترل کامل از {platform}. یک گزینه را انتخاب کنید:",
        "btn_models": "مدل‌ها",
        "btn_free": "مدل‌های رایگان",
        "btn_lang": "زبان",
        "btn_settings": "تنظیمات",
        "btn_tools": "ابزارها",
        "btn_speed": "سرعت",
        "btn_status": "وضعیت",
        "btn_help": "راهنما",
        "btn_reset": "بازگشت به پیش‌فرض",
        "btn_refresh": "به‌روزرسانی",
        "btn_back": "بازگشت",
        "btn_close": "بستن",
        "choose_language": "🌐 زبان بات را انتخاب کنید:",
        "language_set": "زبان روی فارسی تنظیم شد.",
        "choose_provider": "🧠 ارائه‌دهنده مدل را انتخاب کنید:",
        "choose_model": "یک مدل برای {provider} انتخاب کنید:",
        "model_set": "مدل تنظیم شد: {provider} / {model}",
        "provider_set": "ارائه‌دهنده تنظیم شد: {provider}",
        "free_title": "🆓 پلن رایگان zuzo — مدل‌های رایگان (بدون کلید API)",
        "free_subtitle": "روی یک مدل بزنید تا مدل اصلی شود. سرویس‌های بدون کلید: Pollinations و Ollama / LM Studio محلی.",
        "free_set": "مدل رایگان فعال شد: {model} ({base})",
        "free_tools": "ابزار سریع متن (بدون کلید): /clean <متن> — /edit <متن> — /sort <متن> — /summary <متن> — /translate <متن>",
        "settings_title": "⚙️ تنظیمات",
        "settings_subtitle": "برای تغییر روی گزینه بزنید. تغییرات روی نوبت‌های جدید اعمال می‌شود.",
        "toggle_streaming": "پاسخ‌های استریمی",
        "toggle_fast": "حالت سریع (service_tier)",
        "toggle_relay": "اجازه سرورهای واسط",
        "toggle_tools_all": "فعال‌سازی همه ابزارها",
        "toggle_tools_off": "غیرفعال‌سازی ابزارهای اضافه",
        "tools_title": "🧰 ابزارها",
        "tools_subtitle": "ابزارهای در دسترس ایجنت. ابزارست‌های غیرفعال: {disabled}",
        "speed_title": "⚡ سرعت",
        "speed_subtitle": "پروفایل سرعت فعلی: {speed}. حالت سریع در ارائه‌دهنده‌های پشتیبانی‌شده اولویت سرعت را فعال می‌کند.",
        "speed_boost": "افزایش سرعت",
        "speed_normal": "سرعت عادی",
        "status_title": "📊 وضعیت",
        "status_model": "مدل: {model}",
        "status_provider": "ارائه‌دهنده: {provider}",
        "status_lang": "زبان بات: {lang}",
        "status_stream": "استریم: {value}",
        "status_fast": "حالت سریع: {value}",
        "status_relay": "اتصال به سرور واسط: {value}",
        "status_disabled_tools": "ابزارست‌های غیرفعال: {value}",
        "status_free": "ارائه‌دهنده رایگان بدون کلید: {value}",
        "relay_blocked": "قطع شده (نسخه کاستوم)",
        "relay_allowed": "مجاز",
        "on": "روشن",
        "off": "خاموش",
        "saved": "ذخیره شد.",
        "reset_done": "پیش‌فرض‌ها بازگردانده شد: استریم روشن، حالت سریع روشن، سرور واسط قطع.",
        "help_title": "❔ بات هارنس ایجنت",
        "help_text": "از دکمه‌ها یا این دستورها استفاده کنید:\n/panel — باز کردن پنل\n/lang — انتخاب زبان (فارسی / English)\n/models — انتخاب مدل\n/free — مدل‌های رایگان بدون کلید\n/clean <متن> — تمیزسازی متن\n/edit <متن> — ویرایش متن\n/sort <متن> — مرتب‌سازی خطوط\n/summary <متن> — خلاصه‌سازی\n/translate <متن> — ترجمه به انگلیسی\n/hstatus — وضعیت ایجنت\nپیام‌های عادی شما به ایجنت می‌رود.",
        "unknown": "عملیات ناشناس.",
        "error": "انجام نشد: {error}",
        "tool_usage": "روش استفاده: {cmd} <متن>",
        "tool_thinking": "در حال پردازش با مدل سریع رایگان...",
        "tool_engine": "موتور: {engine}",
        "cmd_menu": ["پنل", "منو"],
    },
}


def normalize_lang(value: object) -> str:
    raw = str(value or "").strip().lower()
    if raw in ("fa", "fa-ir", "persian", "farsi", "فارسی", "parsi"):
        return "fa"
    if raw in ("en", "en-us", "english"):
        return "en"
    return DEFAULT_BOT_LANGUAGE


def get_lang() -> str:
    try:
        from harness import config_bridge
        raw = config_bridge.get_value("harness.bot_language", "")
        if raw:
            return normalize_lang(raw)
    except Exception:
        pass
    return DEFAULT_BOT_LANGUAGE


def set_lang(lang: str) -> str:
    code = normalize_lang(lang)
    try:
        from harness import config_bridge
        config_bridge.set_values({"harness.bot_language": code})
    except Exception:
        pass
    return code


def t(code: str, key: str, **kwargs: object) -> str:
    catalog = _MESSAGES.get(code) or _MESSAGES[DEFAULT_BOT_LANGUAGE]
    text = catalog.get(key) or _MESSAGES["en"].get(key) or key
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text
