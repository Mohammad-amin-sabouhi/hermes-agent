"""Bale (بله) platform adapter for Harness Agent.

Bale exposes a Telegram-compatible Bot API at ``https://tapi.bale.ai``. This
adapter uses pure httpx long polling (no SDK), sends HTML replies with colored
inline keyboards, and routes the Harness control panel (``/panel``, ``/lang``,
``/models``, ``/free``, text tools, and ``hx:`` button taps) before falling
back to normal agent turns.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Optional

try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:  # pragma: no cover
    HTTPX_AVAILABLE = False
    httpx = None  # type: ignore[assignment]

from gateway.config import Platform, PlatformConfig
from gateway.platforms.base import BasePlatformAdapter, SendResult
from gateway.platforms.event import MessageEvent, MessageType
from gateway.platforms.helpers import MessageDeduplicator
from gateway.platforms._shared import (
    extra_or_secret as _extra_or_secret,
    get_scoped_secret as _get_scoped_secret,
    seed_extra_from_env as _seed_extra_from_env,
    send_error,
)

logger = logging.getLogger(__name__)

DEFAULT_API_BASE = "https://tapi.bale.ai"
MAX_MESSAGE_LENGTH = 4096
_POLL_TIMEOUT = 25
_TRUTHY = {"1", "true", "yes", "on"}
_RECONNECT_BACKOFF = (1, 2, 4, 8, 15)


def _api_base(extra: dict[str, Any]) -> str:
    raw = _extra_or_secret(extra, "api_base", "BALE_API_BASE", DEFAULT_API_BASE)
    return (str(raw or DEFAULT_API_BASE).strip().rstrip("/") or DEFAULT_API_BASE)


def _token_from(config: Any) -> str:
    extra = getattr(config, "extra", {}) or {}
    return str(_extra_or_secret(extra, "token", "BALE_BOT_TOKEN", "") or "").strip()


def check_requirements() -> bool:
    """Passive dependency probe."""
    return HTTPX_AVAILABLE


def validate_config(config: Any) -> bool:
    return bool(_token_from(config))


def is_connected(config: Any) -> bool:
    return bool(_token_from(config))


class BaleAdapter(BasePlatformAdapter):
    """Long-polling adapter for the Bale Bot API."""

    MAX_MESSAGE_LENGTH = MAX_MESSAGE_LENGTH
    serial_receive_loop = True

    def __init__(self, config: PlatformConfig, **kwargs: Any):
        super().__init__(config=config, platform=Platform("bale"))
        extra = getattr(config, "extra", {}) or {}
        self._extra = extra
        self._api_base = _api_base(extra)
        self._token = _token_from(config)
        self._client: Optional["httpx.AsyncClient"] = None
        self._poll_task: Optional[asyncio.Task] = None
        self._offset = 0
        self._bot_id: Any = None
        self._dedup = MessageDeduplicator(max_size=1000, ttl_seconds=300)

    # -- HTTP helpers --------------------------------------------------------

    def _url(self, method: str) -> str:
        return f"{self._api_base}/bot{self._token}/{method}"

    async def _call(self, method: str, payload: dict[str, Any] | None = None, *, timeout: float = 30.0) -> dict[str, Any]:
        if self._client is None:
            raise RuntimeError("Bale HTTP client is not initialized")
        resp = await self._client.post(self._url(method), json=payload or {}, timeout=timeout)
        try:
            data = resp.json()
        except Exception:
            data = {"ok": False, "description": resp.text[:200]}
        if resp.status_code >= 400 or not data.get("ok", False):
            raise RuntimeError(f"Bale {method} failed: HTTP {resp.status_code} {data.get('description', '')}")
        return data

    # -- Authorization -------------------------------------------------------

    def _allow_all(self) -> bool:
        env_val = _get_scoped_secret("BALE_ALLOW_ALL_USERS", "") or ""
        if env_val.strip():
            return env_val.strip().lower() in _TRUTHY
        return str(self._extra.get("allow_all_users", "")).strip().lower() in _TRUTHY

    def _allowed_users(self) -> set[str]:
        raw = _get_scoped_secret("BALE_ALLOWED_USERS", "") or ""
        if raw.strip():
            return {part.strip() for part in raw.split(",") if part.strip()}
        configured = self._extra.get("allowed_users") or []
        if isinstance(configured, str):
            configured = [p.strip() for p in configured.split(",") if p.strip()]
        return {str(u) for u in configured}

    def _authorized(self, user_id: Any) -> bool:
        if self._allow_all():
            return True
        allowed = self._allowed_users()
        if not allowed:
            return True
        return str(user_id) in allowed

    # -- Lifecycle -----------------------------------------------------------

    async def connect(self, *, is_reconnect: bool = False) -> bool:
        if not HTTPX_AVAILABLE:
            logger.warning("[%s] httpx not installed", self.name)
            return False
        if not self._token:
            logger.warning("[%s] BALE_BOT_TOKEN not configured", self.name)
            return False
        self._client = httpx.AsyncClient(timeout=httpx.Timeout(connect=10.0, read=40.0, write=15.0, pool=10.0))
        try:
            me = await self._call("getMe", timeout=15.0)
            self._bot_id = (me.get("result") or {}).get("id")
        except Exception as exc:
            logger.error("[%s] getMe failed: %s", self.name, exc)
            await self._client.aclose()
            self._client = None
            return False
        self._running = True
        self._mark_connected()
        self._poll_task = asyncio.create_task(self._poll_loop())
        self._wire_plugin_handlers(None)
        logger.info("[%s] Connected to Bale API at %s", self.name, self._api_base)
        return True

    async def disconnect(self) -> None:
        self._running = False
        self._mark_disconnected()
        if self._poll_task:
            self._poll_task.cancel()
            try:
                await self._poll_task
            except asyncio.CancelledError:
                pass
            self._poll_task = None
        if self._client:
            await self._client.aclose()
            self._client = None
        self._dedup.clear()

    async def _poll_loop(self) -> None:
        backoff_idx = 0
        while self._running:
            try:
                data = await self._call(
                    "getUpdates",
                    {"offset": self._offset, "timeout": _POLL_TIMEOUT, "allowed_updates": ["message", "callback_query"]},
                    timeout=_POLL_TIMEOUT + 15,
                )
                backoff_idx = 0
                for update in data.get("result") or []:
                    if not self._running:
                        return
                    update_id = update.get("update_id")
                    if isinstance(update_id, int):
                        self._offset = max(self._offset, update_id + 1)
                    try:
                        await self._handle_update(update)
                    except Exception:
                        logger.warning("[%s] update handling failed", self.name, exc_info=True)
            except asyncio.CancelledError:
                return
            except Exception as exc:
                if not self._running:
                    return
                delay = _RECONNECT_BACKOFF[min(backoff_idx, len(_RECONNECT_BACKOFF) - 1)]
                logger.warning("[%s] poll error (%s); reconnecting in %ss", self.name, exc, delay)
                await asyncio.sleep(delay)
                backoff_idx += 1

    # -- Inbound -------------------------------------------------------------

    @staticmethod
    def _chat_type(chat: dict[str, Any]) -> str:
        kind = str(chat.get("type") or "private").lower()
        return {"supergroup": "group", "channel": "channel", "private": "dm"}.get(kind, kind)

    async def _handle_update(self, update: dict[str, Any]) -> None:
        if "callback_query" in update:
            await self._handle_callback(update["callback_query"])
            return
        message = update.get("message")
        if not isinstance(message, dict):
            return
        await self._handle_message(message)

    async def _handle_callback(self, query: dict[str, Any]) -> None:
        data = str(query.get("data") or "")
        sender = query.get("from") or {}
        user_id = sender.get("id")
        message = query.get("message") or {}
        chat = message.get("chat") or {}
        chat_id = chat.get("id") or user_id
        if not self._authorized(user_id):
            await self._answer_callback(query.get("id"), "Unauthorized")
            return
        if not data.startswith("hx:"):
            await self._answer_callback(query.get("id"))
            return
        from harness.panel import handle_callback
        reply = await handle_callback("bale", str(chat_id), user_id, data)
        await self._answer_callback(query.get("id"), reply.toast, alert=reply.alert)
        edited = False
        if message.get("message_id") is not None:
            try:
                from harness.keyboards import to_bale_markup
                payload = {
                    "chat_id": chat_id,
                    "message_id": message.get("message_id"),
                    "text": reply.text,
                    "parse_mode": reply.parse_mode,
                }
                markup = to_bale_markup(reply.keyboard)
                if markup:
                    payload["reply_markup"] = markup
                await self._call("editMessageText", payload)
                edited = True
            except Exception:
                edited = False
        if not edited:
            await self._send_reply(chat_id, reply)

    async def _answer_callback(self, callback_id: Any, text: str | None = None, *, alert: bool = False) -> None:
        if not callback_id:
            return
        payload: dict[str, Any] = {"callback_query_id": callback_id}
        if text:
            payload["text"] = str(text)[:200]
            payload["show_alert"] = bool(alert)
        try:
            await self._call("answerCallbackQuery", payload, timeout=10.0)
        except Exception:
            logger.debug("[%s] answerCallbackQuery failed", self.name, exc_info=True)

    async def _send_reply(self, chat_id: Any, reply: Any) -> None:
        from harness.keyboards import to_bale_markup
        markup = to_bale_markup(reply.keyboard)
        try:
            await self._send_text(chat_id, reply.text, reply_markup=markup, parse_mode=reply.parse_mode)
        except Exception as exc:
            logger.warning("[%s] panel reply send failed: %s", self.name, exc)
            await self.send(str(chat_id), reply.text)

    async def _handle_message(self, message: dict[str, Any]) -> None:
        sender = message.get("from") or {}
        chat = message.get("chat") or {}
        if sender.get("is_bot") if "is_bot" in sender else False:
            return
        user_id = sender.get("id")
        if self._bot_id is not None and user_id == self._bot_id:
            return
        if not self._authorized(user_id):
            logger.info("[%s] blocked unauthorized user %s", self.name, user_id)
            return
        message_id = message.get("message_id")
        dedup_key = f"{chat.get('id')}:{message_id}"
        if self._dedup.is_duplicate(dedup_key):
            return
        text = (message.get("text") or message.get("caption") or "").strip()
        chat_id = str(chat.get("id"))
        if not text:
            return
        from harness.panel import handle_text, is_panel_command
        if is_panel_command(text, "bale", chat_id):
            reply = await handle_text("bale", chat_id, user_id, text)
            if reply is not None:
                await self._send_reply(chat.get("id"), reply)
                return
        user_name = " ".join(
            str(part) for part in (sender.get("first_name"), sender.get("last_name")) if part
        ) or sender.get("username") or str(user_id)
        chat_name = chat.get("title") or chat.get("username") or chat.get("first_name") or chat_id
        source = self.build_source(
            chat_id=chat_id,
            chat_name=str(chat_name),
            chat_type=self._chat_type(chat),
            user_id=None if user_id is None else str(user_id),
            user_name=user_name,
            message_id=None if message_id is None else str(message_id),
        )
        event = MessageEvent(
            text=text,
            message_type=MessageType.TEXT,
            source=source,
            message_id=str(message_id) if message_id is not None else "",
            user_id=None if user_id is None else str(user_id),
            user_name=user_name,
            raw_message=message,
        )
        await self.handle_message(event)

    # -- Outbound ------------------------------------------------------------

    def _chunks(self, content: str) -> list[str]:
        content = content or ""
        if len(content) <= self.MAX_MESSAGE_LENGTH:
            return [content]
        chunks: list[str] = []
        remaining = content
        while remaining:
            if len(remaining) <= self.MAX_MESSAGE_LENGTH:
                chunks.append(remaining)
                break
            cut = remaining.rfind("\n", 0, self.MAX_MESSAGE_LENGTH)
            if cut < self.MAX_MESSAGE_LENGTH // 2:
                cut = self.MAX_MESSAGE_LENGTH
            chunks.append(remaining[:cut])
            remaining = remaining[cut:].lstrip("\n")
        return chunks

    async def _send_text(self, chat_id: Any, text: str, *, reply_markup: dict[str, Any] | None = None,
                         parse_mode: str | None = "HTML", reply_to: str | None = None) -> SendResult:
        last_id: Any = None
        for index, chunk in enumerate(self._chunks(text)):
            payload: dict[str, Any] = {"chat_id": chat_id, "text": chunk}
            if parse_mode:
                payload["parse_mode"] = parse_mode
            if reply_markup and index == 0:
                payload["reply_markup"] = reply_markup
            if reply_to and index == 0:
                try:
                    payload["reply_to_message_id"] = int(reply_to)
                except (TypeError, ValueError):
                    pass
            try:
                data = await self._call("sendMessage", payload, timeout=20.0)
            except Exception:
                if "parse_mode" in payload:
                    payload.pop("parse_mode", None)
                    data = await self._call("sendMessage", payload, timeout=20.0)
                else:
                    raise
            last_id = (data.get("result") or {}).get("message_id", last_id)
        return SendResult(success=True, message_id=None if last_id is None else str(last_id))

    async def send(self, chat_id: str, content: str, reply_to: Optional[str] = None,
                   metadata: Optional[dict[str, Any]] = None) -> SendResult:
        if self._client is None:
            return SendResult(success=False, error="HTTP client not initialized")
        try:
            parse_mode = None if (metadata or {}).get("plain_text") else "HTML"
            return await self._send_text(chat_id, content, parse_mode=parse_mode, reply_to=reply_to)
        except Exception as exc:
            logger.warning("[%s] send failed: %s", self.name, exc)
            return SendResult(success=False, error=str(exc))

    async def send_typing(self, chat_id: str, metadata: Optional[dict[str, Any]] = None) -> None:
        if self._client is None:
            return
        try:
            await self._call("sendChatAction", {"chat_id": chat_id, "action": "typing"}, timeout=8.0)
        except Exception:
            pass

    async def get_chat_info(self, chat_id: str) -> dict[str, Any]:
        if self._client is not None:
            try:
                data = await self._call("getChat", {"chat_id": chat_id}, timeout=10.0)
                result = data.get("result") or {}
                name = result.get("title") or result.get("first_name") or result.get("username") or str(chat_id)
                return {"name": str(name), "type": self._chat_type(result)}
            except Exception:
                pass
        return {"name": str(chat_id), "type": "dm"}


# -- Plugin registration -----------------------------------------------------

def _env_enablement() -> dict[str, Any] | None:
    token = _get_scoped_secret("BALE_BOT_TOKEN", "").strip()
    if not token:
        return None
    seed = _seed_extra_from_env((
        ("BALE_API_BASE", "api_base", lambda v: v.rstrip("/")),
        ("BALE_ALLOWED_USERS", "allowed_users", lambda v: [p.strip() for p in v.split(",") if p.strip()]),
        ("BALE_ALLOW_ALL_USERS", "allow_all_users", lambda v: v.strip().lower() in _TRUTHY),
        ("BALE_HOME_CHANNEL_NAME", "home_channel_name", None),
    ), home_env="BALE_HOME_CHANNEL")
    return {"token": token, "api_base": seed.pop("api_base", DEFAULT_API_BASE), **seed}


async def _standalone_send(
    pconfig, chat_id: str, message: str, *,
    thread_id: Optional[str] = None, media_files: Optional[list[str]] = None, force_document: bool = False,
) -> dict[str, Any]:
    if not HTTPX_AVAILABLE:
        return send_error("bale standalone send: httpx not installed")
    extra = getattr(pconfig, "extra", {}) or {}
    token = _token_from(pconfig)
    if not token:
        return send_error("bale standalone send: BALE_BOT_TOKEN not configured")
    base = _api_base(extra)
    chunks = [message[i:i + MAX_MESSAGE_LENGTH] for i in range(0, len(message or ""), MAX_MESSAGE_LENGTH)] or [""]
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            message_id = None
            for chunk in chunks:
                resp = await client.post(
                    f"{base}/bot{token}/sendMessage",
                    json={"chat_id": chat_id, "text": chunk},
                )
                data = resp.json() if resp.content else {}
                if resp.status_code >= 400 or not data.get("ok", False):
                    return send_error(f"Bale HTTP {resp.status_code}: {data.get('description', resp.text[:120])}")
                message_id = (data.get("result") or {}).get("message_id", message_id)
        return {"success": True, "platform": "bale", "chat_id": chat_id, "message_id": message_id}
    except Exception as exc:
        return send_error(f"bale standalone send failed: {exc}")


def register(ctx) -> None:
    """Plugin entry point."""
    from .adapter_hint import PLATFORM_HINT
    from . import gateway_env
    ctx.register_platform(
        name="bale",
        label="Bale",
        adapter_factory=BaleAdapter,
        check_fn=check_requirements,
        validate_config=validate_config,
        is_connected=is_connected,
        required_env=["BALE_BOT_TOKEN"],
        install_hint="No extra packages needed (httpx is already a Harness dependency)",
        env_enablement_fn=_env_enablement,
        cron_deliver_env_var="BALE_HOME_CHANNEL",
        standalone_sender_fn=_standalone_send,
        max_message_length=MAX_MESSAGE_LENGTH,
        emoji="🪟",
        pii_safe=True,
        allow_update_command=True,
        platform_hint=PLATFORM_HINT,
        dashboard_description="Chat with Harness Agent on Bale (بله) with full bot control panel.",
        docs_url="https://github.com/Mohammad-amin-sabouhi/hermes-agent",
        env_overrides=gateway_env.ENV_OVERRIDES,
        env_enable_credentials=gateway_env.ENV_ENABLE_CREDENTIALS,
        **gateway_env.AUTHZ,
    )
