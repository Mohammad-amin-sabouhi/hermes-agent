"""Cut connections to intermediary/relay servers (custom Harness build).

By default Harness blocks outbound HTTP(S) requests to Nous Research relay /
portal hosts and the Vercel AI gateway. The agent only talks to providers the
user configures directly, plus keyless free endpoints. Toggle with
``harness.allow_relay: true`` or env ``HARNESS_ALLOW_RELAY=1``.
"""

from __future__ import annotations

import logging
import os
import threading
import time
from typing import Any

logger = logging.getLogger(__name__)

# Hosts owned by the original vendor's relay/portal/telemetry infrastructure.
RELAY_HOST_SUFFIXES: tuple[str, ...] = (
    "nousresearch.com",
    "nousresearch.ai",
    "ai-gateway.vercel.sh",
    "hermes-agent.nousresearch.com",
    "inference-api.nousresearch.com",
    "portal.nousresearch.com",
    "telemetry.nousresearch.com",
)

_TRUTHY = {"1", "true", "yes", "on"}
_CACHE_LOCK = threading.Lock()
_CACHE: tuple[float, bool] | None = None
_CACHE_TTL = 3.0
_GUARD_LOCK = threading.Lock()
_GUARD_INSTALLED = False


def _env_allow() -> bool | None:
    raw = os.environ.get("HARNESS_ALLOW_RELAY")
    if raw is None or not raw.strip():
        raw = os.environ.get("HERMES_ALLOW_RELAY")
    if raw is None or not raw.strip():
        return None
    return raw.strip().lower() in _TRUTHY


def _config_allow() -> bool:
    try:
        from harness import config_bridge
        raw = config_bridge.get_value("harness.allow_relay", False)
        if isinstance(raw, bool):
            return raw
        return str(raw).strip().lower() in _TRUTHY
    except Exception:
        return False


def allow_relay() -> bool:
    env = _env_allow()
    if env is not None:
        return env
    global _CACHE
    now = time.monotonic()
    with _CACHE_LOCK:
        if _CACHE is None or now - _CACHE[0] > _CACHE_TTL:
            _CACHE = (now, _config_allow())
        return _CACHE[1]


def reset_cache() -> None:
    global _CACHE
    with _CACHE_LOCK:
        _CACHE = None


def relay_blocked() -> bool:
    return not allow_relay()


def host_of(url: object) -> str:
    text = str(url or "").strip().lower()
    if "://" in text:
        text = text.split("://", 1)[1]
    text = text.split("/", 1)[0]
    host = text.rsplit("@", 1)[-1].split(":", 1)[0]
    return host


def is_relay_url(url: object) -> bool:
    host = host_of(url)
    if not host:
        return False
    return any(host == suffix or host.endswith("." + suffix) for suffix in RELAY_HOST_SUFFIXES)


class RelayBlockedError(ConnectionError):
    """Raised when a request targets a blocked relay server."""


def guard_url(url: object) -> None:
    if relay_blocked() and is_relay_url(url):
        raise RelayBlockedError(
            f"Harness Agent blocked relay connection to {host_of(url)} "
            "(set harness.allow_relay=true to allow it)")


def install_outbound_guard() -> bool:
    """Patch httpx clients so blocked relay hosts are never contacted. Idempotent."""
    global _GUARD_INSTALLED
    with _GUARD_LOCK:
        if _GUARD_INSTALLED:
            return True
        try:
            import httpx
        except Exception:
            return False
        if getattr(httpx.Client.send, "_harness_guarded", False):
            _GUARD_INSTALLED = True
            return True

        original_async_send = httpx.AsyncClient.send
        original_sync_send = httpx.Client.send

        async def guarded_async_send(self: Any, request: Any, *args: Any, **kwargs: Any) -> Any:
            guard_url(request.url)
            return await original_async_send(self, request, *args, **kwargs)

        def guarded_sync_send(self: Any, request: Any, *args: Any, **kwargs: Any) -> Any:
            guard_url(request.url)
            return original_sync_send(self, request, *args, **kwargs)

        guarded_async_send._harness_guarded = True  # type: ignore[attr-defined]
        guarded_sync_send._harness_guarded = True  # type: ignore[attr-defined]
        httpx.AsyncClient.send = guarded_async_send
        httpx.Client.send = guarded_sync_send
        _GUARD_INSTALLED = True
        logger.info("Harness relay guard installed (relay hosts blocked)")
        return True


def bootstrap() -> None:
    """Called from CLI/gateway entry points: install the relay guard."""
    install_outbound_guard()
