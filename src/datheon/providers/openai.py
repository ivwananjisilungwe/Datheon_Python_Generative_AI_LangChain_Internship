"""OpenAI provider adapter (lazy SDK import).

Importing ``openai`` is deferred to method calls so the foundation works
without the SDK installed. Missing SDK/key raises ``ProviderError``.
"""

import json
from collections.abc import AsyncIterator

from .base import AbstractProvider, ProviderError


class OpenAIProvider(AbstractProvider):
    """OpenAI chat completion with JSON-mode structured output."""

    is_mock = False

    def __init__(self, model: str, api_key: str | None = None, **kwargs):
        super().__init__(model=model, api_key=api_key, **kwargs)
        if not api_key:
            raise ProviderError(
                "OPENAI_API_KEY is not set. Put your key in .env (paid credits "
                "may be required — this internship targets K0 via Gemini free tier).",
                provider="openai",
            )

    def _make_client(self):
        try:
            from openai import AsyncOpenAI  # noqa: PLC0415  (deliberate lazy SDK import)
        except ImportError as exc:
            raise ProviderError(
                "openai SDK is not installed in this environment. "
                "Install it into a compatible Python env: pip install openai",
                provider="openai",
                original=exc,
            ) from exc
        return AsyncOpenAI(api_key=self.api_key)

    async def complete_structured(self, prompt, schema, temperature=0.1, max_tokens=None):  # type: ignore[override]
        client = self._make_client()
        full_prompt = (
            prompt
            + "\n\nRespond with ONLY valid JSON matching this JSON schema:\n"
            + json.dumps(schema.model_json_schema())
        )
        try:
            completion = await client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": full_prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
                response_format={"type": "json_object"},
            )
            content = completion.choices[0].message.content or "{}"
            return schema.model_validate_json(content)
        except ProviderError:
            raise
        except Exception as exc:
            raise ProviderError(
                f"OpenAI structured completion failed: {exc}",
                provider="openai",
                original=exc,
            ) from exc

    async def stream_text(self, prompt, temperature=0.1, max_tokens=None) -> AsyncIterator[str]:
        client = self._make_client()
        stream = await client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta.content if chunk.choices else None
            if delta:
                yield delta

    def count_tokens(self, text: str) -> int:
        return max(1, len(text) // 4)

    def get_provider_name(self) -> str:
        return "openai"
