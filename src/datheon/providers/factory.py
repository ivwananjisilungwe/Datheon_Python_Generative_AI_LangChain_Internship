"""Provider factory: selects Gemini/OpenAI/Mock from Settings."""

from datheon.config.settings import Settings, get_settings
from datheon.providers.base import AbstractProvider, ProviderError
from datheon.providers.gemini import GeminiProvider
from datheon.providers.mock import MockProvider
from datheon.providers.openai import OpenAIProvider


def get_provider(
    provider: str | None = None,
    mock: bool = False,
    settings: Settings | None = None,
) -> AbstractProvider:
    """Return a provider instance.

    Args:
        provider: Override Settings.LLM_PROVIDER ("gemini"|"openai"|"mock").
        mock: Force the deterministic mock provider (tests/offline).
        settings: Settings instance (defaults to cached get_settings()).

    Raises:
        ProviderError: Live provider requested but its API key is missing.
    """
    s = settings or get_settings()
    name = "mock" if mock else (provider or s.LLM_PROVIDER)

    if name == "mock":
        return MockProvider()
    if name == "gemini":
        return GeminiProvider(model=s.GEMINI_MODEL, api_key=s.GEMINI_API_KEY or None)
    if name == "openai":
        return OpenAIProvider(model=s.OPENAI_MODEL, api_key=s.OPENAI_API_KEY or None)
    raise ProviderError(f"Unknown provider: {name!r}", provider=str(name))


class ProviderFactory:
    """Thin OO wrapper around get_provider (convenience for task code)."""

    @staticmethod
    def create(**kwargs) -> AbstractProvider:
        return get_provider(**kwargs)
