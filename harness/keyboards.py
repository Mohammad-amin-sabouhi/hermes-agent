"""Colored "glass" inline keyboards shared by Telegram and Bale.

Both platforms accept Telegram-style ``inline_keyboard`` rows of
``{text, callback_data}`` buttons. Colors are carried by colored glass tiles
so they render on every client; Telegram-only extras are added when available.
"""

from __future__ import annotations

from typing import Any

TILES = {
    "blue": "🟦",
    "green": "🟩",
    "red": "🟥",
    "yellow": "🟨",
    "purple": "🟪",
    "orange": "🟧",
    "pink": "🩷",
    "ice": "🧊",
    "glass": "🪟",
    "black": "⬛",
}


def btn(text: str, data: str, tone: str = "glass") -> dict[str, str]:
    """One colored inline button. ``data`` must be <= 64 bytes."""
    tile = TILES.get(tone, TILES["glass"])
    return {"text": f"{tile} {text}", "callback_data": data[:64]}


def rows(*row: list[dict[str, str]]) -> list[list[dict[str, str]]]:
    return [list(r) for r in row if r]


def to_telegram_markup(keyboard: list[list[dict[str, str]]] | None) -> Any:
    """Convert to python-telegram-bot ``InlineKeyboardMarkup`` (None on failure)."""
    if not keyboard:
        return None
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(text=b["text"], callback_data=b["callback_data"]) for b in row]
        for row in keyboard if row
    ])


def to_bale_markup(keyboard: list[list[dict[str, str]]] | None) -> dict[str, Any] | None:
    """Convert to a raw Bot API ``reply_markup`` dict."""
    if not keyboard:
        return None
    return {"inline_keyboard": [
        [{"text": b["text"], "callback_data": b["callback_data"]} for b in row]
        for row in keyboard if row
    ]}
