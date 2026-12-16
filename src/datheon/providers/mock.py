"""Deterministic mock LLM provider for offline tests.

Mock outputs are ALWAYS labelled as mock (``is_mock=True`` and a ``[MOCK]``
marker in streamed text) so they can never be mistaken for genuine
LLM responses.
"""

from typing import Any

from pydantic import BaseModel

from .base import AbstractProvider, ProviderError


class MockProvider(AbstractProvider[BaseModel]):
    """Canned-response provider. No network, no API key, fully deterministic."""

    is_mock = True

    def __init__(self, model: str = "mock-deterministic", canned: dict[str, dict[str, Any]] | None = None):
        super().__init__(model=model, api_key=None)
        self._canned: dict[str, dict[str, Any]] = dict(canned or {})
        self.calls: list[dict[str, Any]] = []

    def register_canned(self, schema_name: str, payload: dict[str, Any]) -> None:
        """Register a canned JSON payload for a schema class name."""
        self._canned[schema_name] = payload

    async def complete_structured(self, prompt, schema, temperature=0.1, max_tokens=None):  # noqa: ARG002
        self.calls.append({"schema": schema.__name__, "prompt": prompt[:200]})
        payload = self._canned.get(schema.__name__)
        if payload is None:
            payload = self._default_payload(schema)
        try:
            return schema.model_validate(payload)
        except Exception as exc:  # validation error -> ProviderError
            raise ProviderError(
                f"Mock payload failed validation for {schema.__name__}: {exc}",
                provider=self.get_provider_name(),
                original=exc,
            ) from exc

    async def stream_text(self, prompt, temperature=0.1, max_tokens=None):  # noqa: ARG002
        self.calls.append({"schema": None, "prompt": prompt[:200]})
        text = f"[MOCK RESPONSE - not a real LLM output] I received: {prompt.strip()[:160]}"
        for word in text.split(" "):
            yield word + " "

    def count_tokens(self, text: str) -> int:
        return max(1, len(text) // 4)

    def get_provider_name(self) -> str:
        return "mock"

    @staticmethod
    def _default_payload(schema: type[BaseModel]) -> dict[str, Any]:
        """Build a deterministic payload from schema field types."""
        payload: dict[str, Any] = {}
        for name, field in schema.model_fields.items():
            if field.default is not None and not callable(field.default):
                continue  # let Pydantic apply the declared default
            ann = field.annotation
            if isinstance(ann, str):
                payload[name] = "mock-value"
            elif ann is int:
                payload[name] = 1
            elif ann is float:
                payload[name] = 0.0
            else:
                payload[name] = "mock-value"
        return payload
