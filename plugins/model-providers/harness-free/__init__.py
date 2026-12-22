"""Zuzo Free Plan provider profile — no API key required.

Default endpoint is Pollinations' OpenAI-compatible text API. Local Ollama and
LM Studio work too by setting ``model.base_url`` (the bot's free-models panel
does this for you). Every request is sent directly; no relay is involved.
"""

from typing import Any

from providers import register_provider
from providers.base import ProviderProfile

DEFAULT_BASE_URL = "https://text.pollinations.ai/openai"


class HarnessFreeProfile(ProviderProfile):
    """Keyless provider: route to the configured free endpoint."""

    def runtime_base_url(self, *, api_key: str, default: str, env_url: str) -> str:
        url = (env_url or default or DEFAULT_BASE_URL).strip().rstrip("/")
        return url or DEFAULT_BASE_URL


register_provider(HarnessFreeProfile(
    name="harness-free",
    aliases=("free", "keyless", "noapi", "no-api"),
    display_name="Zuzo Free Plan (no API key)",
    description="Keyless lightweight models: Pollinations cloud + local Ollama/LM Studio",
    signup_url="https://pollinations.ai/",
    env_vars=("HARNESS_FREE_API_KEY", "HARNESS_FREE_BASE_URL"),
    base_url=DEFAULT_BASE_URL,
    fallback_models=("openai-fast", "openai", "mistral", "qwen-coder"),
    default_aux_model="openai-fast",
    supports_model_listing=False,
    supports_health_check=False,
))
