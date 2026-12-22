"""Harness Agent customization layer.

Harness Agent is a customized build of Hermes Agent focused on Telegram, Bale
and server control. This package holds the shared pieces:

- ``i18n``: bot UI strings (Persian + English).
- ``keyboards``: colored "glass" inline keyboards shared by Telegram and Bale.
- ``panel``: the control panel that lets a bot user manage the whole agent.
- ``config_bridge``: safe read/write of ``config.yaml``.
- ``free_models``: keyless model endpoints + fast text tools.
- ``relay``: blocks connections to intermediary/relay servers by default.
"""

BRAND = "Harness Agent"
VERSION = "1.0.6-harness.1"
DEFAULT_BOT_LANGUAGE = "fa"

__all__ = ["BRAND", "VERSION", "DEFAULT_BOT_LANGUAGE"]
