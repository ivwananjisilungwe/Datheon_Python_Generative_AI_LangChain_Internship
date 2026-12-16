"""Abstract base class for LLM providers."""

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator

from pydantic import BaseModel


class ProviderError(Exception):
    """Base exception for provider errors."""

    def __init__(self, message: str, provider: str, original: Exception | None = None):
        super().__init__(message)
        self.provider = provider
        self.original = original


class AbstractProvider[T: BaseModel](ABC):
    """Abstract interface for LLM providers.

    All providers must implement structured completion with Pydantic validation
    and streaming text completion.
    """

    def __init__(self, model: str, api_key: str | None = None, **kwargs):
        self.model = model
        self.api_key = api_key
        self.kwargs = kwargs

    @abstractmethod
    async def complete_structured(
        self,
        prompt: str,
        schema: type[T],
        temperature: float = 0.1,
        max_tokens: int | None = None,
    ) -> T:
        """Complete a prompt and return validated structured output.

        Args:
            prompt: The prompt to send to the model
            schema: Pydantic model class for validation
            temperature: Sampling temperature (0.0-1.0)
            max_tokens: Maximum tokens in response

        Returns:
            Validated instance of schema

        Raises:
            ProviderError: On API error or validation failure
        """
        ...

    @abstractmethod
    def stream_text(
        self,
        prompt: str,
        temperature: float = 0.1,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        """Stream text completion tokens.

        Args:
            prompt: The prompt to send to the model
            temperature: Sampling temperature
            max_tokens: Maximum tokens in response

        Yields:
            Text chunks as they arrive
        """
        ...

    @abstractmethod
    def count_tokens(self, text: str) -> int:
        """Estimate token count for a text string.

        Args:
            text: Input text

        Returns:
            Estimated token count
        """
        ...

    @abstractmethod
    def get_provider_name(self) -> str:
        """Return provider identifier (e.g., 'gemini', 'openai', 'mock')."""
        ...

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        return None
