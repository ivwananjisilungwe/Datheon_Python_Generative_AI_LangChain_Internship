"""Provider factory: selects Gemini/OpenAI/NVIDIA/Mock from Settings."""

from datheon.config.settings import Settings, get_settings
from datheon.providers.base import AbstractProvider, ProviderError
from datheon.providers.gemini import GeminiProvider
from datheon.providers.mock import MockProvider
from datheon.providers.nvidia import NVIDIAProvider
from datheon.providers.openai import OpenAIProvider


def get_provider(  # noqa: PLR0913 - explicit provider-selection options
    provider: str | None = None,
    mock: bool = False,
    settings: Settings | None = None,
    model: str | None = None,
    timeout_seconds: int | None = None,
    mock_scenario: str = "valid",
    mock_canned: dict | None = None,
) -> AbstractProvider:
    """Return a provider instance.

    Args:
        provider: Override Settings.LLM_PROVIDER ("gemini"|"openai"|"nvidia"|"mock").
        mock: Force the deterministic mock provider (tests/offline).
        settings: Settings instance (defaults to cached get_settings()).
        model: Model override (defaults to the provider's Settings model).
        timeout_seconds: Request timeout override (defaults to API_TIMEOUT).
        mock_scenario: Deterministic MockProvider failure scenario.

    Raises:
        ProviderError: Live provider requested but its API key is missing.
    """
    s = settings or get_settings()
    name = "mock" if mock else (provider or s.LLM_PROVIDER)
    timeout = int(timeout_seconds if timeout_seconds is not None else s.API_TIMEOUT)

    if name == "mock":
        return MockProvider(
            model=model or "mock-deterministic", canned=mock_canned, scenario=mock_scenario
        )
    if name == "gemini":
        return GeminiProvider(
            model=model or s.GEMINI_MODEL,
            api_key=s.GEMINI_API_KEY or None,
            timeout_seconds=timeout,
        )
    if name == "openai":
        return OpenAIProvider(
            model=model or s.OPENAI_MODEL,
            api_key=s.OPENAI_API_KEY or None,
            timeout_seconds=timeout,
        )
    if name == "nvidia":
        return NVIDIAProvider(
            model=model or s.NVIDIA_MODEL,
            api_key=s.NVIDIA_API_KEY or None,
            timeout_seconds=timeout,
        )
    raise ProviderError(f"Unknown provider: {name!r}", provider=str(name))


class ProviderFactory:
    """Thin OO wrapper around get_provider (convenience for task code)."""

    @staticmethod
    def create(**kwargs) -> AbstractProvider:
        return get_provider(**kwargs)
