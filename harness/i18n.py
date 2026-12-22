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
        "free_subtitle": "Tap a model to use it as the main model. Free endpoints: Kilo AI Gateway, JarvisClaw, API AI Free, OVHcloud and local Ollama / LM Studio.",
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
        "help_text": "Use the buttons or these commands:\n/panel — open this panel\n/lang — language (فارسی / English)\n/models — pick a model\n/providers — add providers, custom endpoints, API keys\n/free — keyless free models and free plans\n/clean <text> — clean text\n/edit <text> — edit text\n/sort <text> — sort lines\n/summary <text> — summarize\n/translate <text> — translate to English\n/hstatus — agent status\nYour normal messages go to the agent.",
        "unknown": "Unknown action.",
        "error": "Could not complete that: {error}",
        "tool_usage": "Usage: {cmd} <text>",
        "tool_thinking": "Working on it with a fast free model...",
        "tool_engine": "engine: {engine}",
        "btn_providers": "Providers",
        "providers_title": "🔌 Providers",
        "providers_subtitle": "Current: {provider} / {model}. Tap a provider to set its key and pick a model, or add your own custom provider.",
        "providers_add": "Add custom provider",
        "providers_free_plans": "Free plans (API key)",
        "providers_custom": "Custom providers",
        "providers_custom_empty": "No custom providers yet.",
        "provider_title": "🔌 {provider}",
        "provider_subtitle": "Key: {key_state}. Tap a model to use it.",
        "btn_set_key": "Set API key",
        "btn_key_set": "Key set",
        "btn_no_key": "No key",
        "btn_delete_provider": "Delete provider",
        "provider_deleted": "Provider deleted: {name}",
        "provider_key_prompt": "🔑 Send the API key for {provider}. It is saved to the agent's .env file.\nSend /cancel to stop.",
        "provider_key_saved": "API key saved for {provider}.",
        "key_missing": "Set an API key for {provider} first.",
        "key_optional_hint": "Get a free key: {signup}",
        "freetier_title": "🔑 Free plans with API key",
        "freetier_subtitle": "These providers have free tiers. Tap one, set your API key, then pick a model. Ollama and LM Studio on localhost work without a key in Free Models.",
        "wiz_cancel_hint": "Send /cancel to stop.",
        "wiz_name": "➕ Custom provider (1/7)\nSend a name for this provider (for example: MyLab).\n{wiz_cancel_hint}",
        "wiz_url": "Custom provider: {name} (2/7)\nSend the API base URL (for example: https://api.example.com/v1).\n{wiz_cancel_hint}",
        "wiz_key": "Custom provider: {name} (3/7)\nSend the API key, or send \"skip\" if this provider has no key.\n{wiz_cancel_hint}",
        "wiz_models": "Custom provider: {name} (4/7)\nSend model names separated by commas, or send \"skip\" to detect them from the server.\n{wiz_cancel_hint}",
        "wiz_api_mode": "Custom provider: {name} (5/7)\nSend the API mode: auto, chat, responses, or anthropic (or send \"skip\" for auto).\n{wiz_cancel_hint}",
        "wiz_headers": "Custom provider: {name} (6/7)\nSend extra HTTP headers as JSON (for example {{\"X-Api-Version\":\"1\"}}), or send \"skip\".\n{wiz_cancel_hint}",
        "wiz_context": "Custom provider: {name} (7/7)\nSend the context length in tokens (for example 128000), or send \"skip\" for auto-detect.\n{wiz_cancel_hint}",
        "wiz_invalid_name": "Send a valid name (at least 1 character).",
        "wiz_invalid_url": "Invalid URL. It must start with http:// or https://. Send it again.",
        "wiz_invalid_api_mode": "Invalid mode. Send auto, chat, responses, anthropic, or skip.",
        "wiz_invalid_headers": "Invalid headers: {error}. Send JSON or Key: Value, or send skip.",
        "wiz_invalid_context": "Invalid context length. Send a number like 128000, or skip.",
        "wiz_detected": "Detected models: {models}",
        "wiz_no_models": "No models detected. Saved without a default model. To set models, run Add custom provider again with the same name/URL.",
        "wiz_local_unreachable": "No local model answered at this URL. Start the local server first, or use Add custom provider.",
        "wiz_saved": "Custom provider saved: {name} ({base})",
        "wiz_saved_active": "Custom provider saved and active: {name} / {model}",
        "wiz_cancelled": "Cancelled.",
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
        "free_subtitle": "روی یک مدل بزنید تا مدل اصلی شود. سرویس‌های بدون کلید: Kilo AI Gateway، JarvisClaw، API AI Free، OVHcloud و Ollama / LM Studio محلی.",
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
        "help_text": "از دکمه‌ها یا این دستورها استفاده کنید:\n/panel — باز کردن پنل\n/lang — انتخاب زبان (فارسی / English)\n/models — انتخاب مدل\n/providers — افزودن ارائه‌دهنده، اندپوینت کاستوم و کلید API\n/free — مدل‌های رایگان بدون کلید و پلن‌های رایگان\n/clean <متن> — تمیزسازی متن\n/edit <متن> — ویرایش متن\n/sort <متن> — مرتب‌سازی خطوط\n/summary <متن> — خلاصه‌سازی\n/translate <متن> — ترجمه به انگلیسی\n/hstatus — وضعیت ایجنت\nپیام‌های عادی شما به ایجنت می‌رود.",
        "unknown": "عملیات ناشناس.",
        "error": "انجام نشد: {error}",
        "tool_usage": "روش استفاده: {cmd} <متن>",
        "tool_thinking": "در حال پردازش با مدل سریع رایگان...",
        "tool_engine": "موتور: {engine}",
        "btn_providers": "ارائه‌دهنده‌ها",
        "providers_title": "🔌 ارائه‌دهنده‌ها",
        "providers_subtitle": "فعلی: {provider} / {model}. روی یک ارائه‌دهنده بزنید تا کلید و مدلش را تنظیم کنید، یا ارائه‌دهنده کاستوم اضافه کنید.",
        "providers_add": "افزودن ارائه‌دهنده کاستوم",
        "providers_free_plans": "پلن‌های رایگان (با کلید)",
        "providers_custom": "ارائه‌دهنده‌های کاستوم",
        "providers_custom_empty": "هنوز ارائه‌دهنده کاستومی ندارید.",
        "provider_title": "🔌 {provider}",
        "provider_subtitle": "کلید: {key_state}. روی یک مدل بزنید تا مدل اصلی شود.",
        "btn_set_key": "تنظیم کلید API",
        "btn_key_set": "کلید تنظیم شده",
        "btn_no_key": "بدون کلید",
        "btn_delete_provider": "حذف ارائه‌دهنده",
        "provider_deleted": "ارائه‌دهنده حذف شد: {name}",
        "provider_key_prompt": "🔑 کلید API برای {provider} را بفرستید. کلید در فایل .env ایجنت ذخیره می‌شود.\nبرای لغو /cancel را بفرستید.",
        "provider_key_saved": "کلید API برای {provider} ذخیره شد.",
        "key_missing": "اول برای {provider} کلید API تنظیم کنید.",
        "key_optional_hint": "دریافت کلید رایگان: {signup}",
        "freetier_title": "🔑 پلن‌های رایگان با کلید API",
        "freetier_subtitle": "این ارائه‌دهنده‌ها پلن رایگان دارند. روی یکی بزنید، کلید API را تنظیم کنید، بعد مدل را انتخاب کنید. Ollama و LM Studio محلی بدون کلید در بخش مدل‌های رایگان کار می‌کنند.",
        "wiz_cancel_hint": "برای لغو /cancel را بفرستید.",
        "wiz_name": "➕ ارائه‌دهنده کاستوم (۱ از ۷)\nیک نام برای این ارائه‌دهنده بفرستید (مثلاً MyLab).\n{wiz_cancel_hint}",
        "wiz_url": "ارائه‌دهنده کاستوم: {name} (۲ از ۷)\nآدرس پایه API را بفرستید (مثلاً https://api.example.com/v1).\n{wiz_cancel_hint}",
        "wiz_key": "ارائه‌دهنده کاستوم: {name} (۳ از ۷)\nکلید API را بفرستید، یا اگر کلید ندارد \"skip\" بفرستید.\n{wiz_cancel_hint}",
        "wiz_models": "ارائه‌دهنده کاستوم: {name} (۴ از ۷)\nنام مدل‌ها را با کاما جدا کنید، یا برای تشخیص خودکار از سرور \"skip\" بفرستید.\n{wiz_cancel_hint}",
        "wiz_api_mode": "ارائه‌دهنده کاستوم: {name} (۵ از ۷)\nحالت API را بفرستید: auto، chat، responses یا anthropic (یا برای خودکار \"skip\").\n{wiz_cancel_hint}",
        "wiz_headers": "ارائه‌دهنده کاستوم: {name} (۶ از ۷)\nهدرهای اضافه HTTP را به شکل JSON بفرستید (مثلاً {{\"X-Api-Version\":\"1\"}})، یا \"skip\".\n{wiz_cancel_hint}",
        "wiz_context": "ارائه‌دهنده کاستوم: {name} (۷ از ۷)\nطول کانتکست را به توکن بفرستید (مثلاً 128000)، یا برای تشخیص خودکار \"skip\".\n{wiz_cancel_hint}",
        "wiz_invalid_name": "یک نام معتبر بفرستید (حداقل ۱ کاراکتر).",
        "wiz_invalid_url": "آدرس نامعتبر است. باید با http:// یا https:// شروع شود. دوباره بفرستید.",
        "wiz_invalid_api_mode": "حالت نامعتبر است. auto، chat، responses، anthropic یا skip بفرستید.",
        "wiz_invalid_headers": "هدر نامعتبر است: {error}. JSON یا Key: Value بفرستید، یا skip.",
        "wiz_invalid_context": "طول کانتکست نامعتبر است. یک عدد مثل 128000 بفرستید، یا skip.",
        "wiz_detected": "مدل‌های تشخیص داده‌شده: {models}",
        "wiz_no_models": "مدلی تشخیص داده نشد. بدون مدل پیش‌فرض ذخیره شد. برای تعیین مدل، دوباره «افزودن ارائه‌دهنده کاستوم» را با همان نام/آدرس اجرا کنید.",
        "wiz_local_unreachable": "هیچ مدل محلی روی این آدرس پاسخ نداد. اول سرور محلی را روشن کنید یا از «افزودن ارائه‌دهنده کاستوم» استفاده کنید.",
        "wiz_saved": "ارائه‌دهنده کاستوم ذخیره شد: {name} ({base})",
        "wiz_saved_active": "ارائه‌دهنده کاستوم ذخیره و فعال شد: {name} / {model}",
        "wiz_cancelled": "لغو شد.",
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
    if "{wiz_cancel_hint}" in text and "wiz_cancel_hint" not in kwargs:
        kwargs["wiz_cancel_hint"] = t(code, "wiz_cancel_hint")
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text
