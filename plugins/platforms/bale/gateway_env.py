"""Bale env -> gateway config bridge (``PlatformEntry.env_overrides``)."""

from gateway.config import Platform
from gateway.platform_env import EnvCred, home_step


ENV_ENABLE_CREDENTIALS = ("BALE_BOT_TOKEN",)
ENV_OVERRIDES = (
    EnvCred(Platform("bale"), ("BALE_BOT_TOKEN",), token="BALE_BOT_TOKEN"),
    home_step(Platform("bale"), "BALE_HOME_CHANNEL"),
)

AUTHZ = {
    "allowed_users_env": "BALE_ALLOWED_USERS",
    "allow_all_env": "BALE_ALLOW_ALL_USERS",
    "allowlist_suppresses_pairing": True,
}
