"""Zuzo Free Plan provider profile — no API key required.

Default endpoint is Kilo AI Gateway's keyless OpenAI-compatible API (free
models, tool calling). JarvisClaw, API AI Free and Pollinations work too by
setting ``model.base_url`` (the bot's free-models panel does this for you).
Every request is sent directly; no relay is involved.
"""

from typing import Any

from providers import register_provider
from providers.base import ProviderProfile

DEFAULT_BASE_URL = "https://ai-gateway.kilo.ai/api/v1"
_NOAUTH_PLACEHOLDER = "harness-free-no-key"


class HarnessFreeProfile(ProviderProfile):
    """Keyless provider: route to the configured free endpoint."""

    def runtime_base_url(self, *, api_key: str, default: str, env_url: str) -> str:
        url = (env_url or default or DEFAULT_BASE_URL).strip().rstrip("/")
        return url or DEFAULT_BASE_URL

    def build_client_kwargs_extras(self, **context: Any) -> dict[str, Any]:
        # Keyless endpoints such as Kilo and JarvisClaw reject ANY Authorization
        # header. Hermes uses a placeholder key so the route counts as configured;
        # strip that header on the wire. A real user key is left untouched.
        import httpx

        placeholder = f"Bearer {_NOAUTH_PLACEHOLDER}"

        def _strip_placeholder_auth(request: httpx.Request) -> None:
            if request.headers.get("authorization") == placeholder:
                request.headers.pop("authorization", None)

        return {
            "http_client": httpx.Client(
                event_hooks={"request": [_strip_placeholder_auth]},
                follow_redirects=True,
            )
        }


register_provider(HarnessFreeProfile(
    name="harness-free",
    aliases=("free", "keyless", "noapi", "no-api"),
    display_name="Zuzo Free Plan (no API key)",
    description="Keyless models: Kilo AI Gateway free models + JarvisClaw/API AI Free/local Ollama/LM Studio",
    signup_url="https://kilo.ai/",
    env_vars=("HARNESS_FREE_API_KEY", "HARNESS_FREE_BASE_URL"),
    base_url=DEFAULT_BASE_URL,
    fallback_models=(
        "kilo-auto/free",
        "openrouter/free",
        "nvidia/nemotron-3.5-super-vl:free",
        "nvidia/nemotron-3.5-lightning:free",
    ),
    default_aux_model="kilo-auto/free",
    supports_model_listing=False,
    supports_health_check=False,
))
