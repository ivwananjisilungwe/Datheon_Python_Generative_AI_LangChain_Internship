"""Google Gemini provider adapter (current ``google-genai`` SDK, lazy import).

The SDK is imported inside methods so the offline foundation works where it
is not installed. A missing SDK or missing API key raises a clear
``ProviderError`` — never a fake success.

Free-tier note: model eligibility changes over time. ``GEMINI_MODEL`` is
configurable on purpose; verify the chosen model is on Google's current
free-tier list (AI Studio pricing page) before first live use — this code
does not hardcode an assumed-free model.
"""

import contextlib
from collections.abc import AsyncIterator
from typing import Any

from datheon.security.secrets import redact_text

from .base import AbstractProvider, ProviderError


def _usage_dict(response: Any) -> dict | None:
    """Extract genuine token usage from a Gemini response (never fabricated)."""
    usage = getattr(response, "usage_metadata", None)
    if usage is None:
        return None
    dump = getattr(usage, "model_dump", None)
    if callable(dump):
        return {k: v for k, v in dump().items() if v is not None}
    return {
        k: getattr(usage, k)
        for k in ("prompt_token_count", "candidates_token_count", "total_token_count")
        if getattr(usage, k, None) is not None
    }


class GeminiProvider(AbstractProvider):
    """Gemini structured + text + streaming completion via google-genai."""

    is_mock = False

    def __init__(self, model: str, api_key: str | None = None, timeout_seconds: int = 60, **kwargs):
        timeout_seconds = int(kwargs.pop("timeout", timeout_seconds))
        super().__init__(model=model, api_key=api_key, **kwargs)
        self.timeout_seconds = timeout_seconds
        if not api_key:
            raise ProviderError(
                "GEMINI_API_KEY is not set. Get a free key at "
                "https://aistudio.google.com/apikey and put it in .env",
                provider="gemini",
            )

    def _client(self):
        try:
            from google.genai import Client  # noqa: PLC0415  (deliberate lazy SDK import)
        except ImportError as exc:
            raise ProviderError(
                "google-genai SDK is not installed in this environment. "
                "Install the current SDK: pip install google-genai",
                provider="gemini",
                original=exc,
            ) from exc
        return Client(api_key=self.api_key)

    def _config(self, types_module, temperature: float, max_tokens: int | None, **extra):
        return types_module.GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=max_tokens or 4096,
            http_options=types_module.HttpOptions(timeout=int(self.timeout_seconds * 1000)),
            **extra,
        )

    async def complete_text(self, prompt, temperature=0.1, max_tokens=None, schema=None):  # noqa: ARG002
        from google.genai import types  # noqa: PLC0415

        client = self._client()
        try:
            response = await client.aio.models.generate_content(
                model=self.model,
                contents=prompt,
                config=self._config(types, temperature, max_tokens),
            )
            self.last_usage = _usage_dict(response)
            return response.text or ""
        except ProviderError:
            raise
        except Exception as exc:
            raise ProviderError(
                f"Gemini text completion failed: {redact_text(str(exc))}",
                provider="gemini",
                original=exc,
            ) from exc
        finally:
            await self._close(client)

    async def complete_structured(self, prompt, schema, temperature=0.1, max_tokens=None):  # type: ignore[override]
        from google.genai import types  # noqa: PLC0415

        client = self._client()
        result = None
        try:
            response = await client.aio.models.generate_content(
                model=self.model,
                contents=prompt,
                config=self._config(
                    types,
                    temperature,
                    max_tokens,
                    response_mime_type="application/json",
                    response_schema=schema,
                ),
            )
            self.last_usage = _usage_dict(response)
            text = response.text or ""
            parsed = getattr(response, "parsed", None)
            if text:
                # Independent local validation (never trust SDK parsing alone).
                result = schema.model_validate_json(text)
            elif isinstance(parsed, schema):
                result = parsed
        except ProviderError:
            raise
        except Exception as exc:
            raise ProviderError(
                f"Gemini structured completion failed: {redact_text(str(exc))}",
                provider="gemini",
                original=exc,
            ) from exc
        finally:
            await self._close(client)
        if result is None:
            raise ProviderError("Gemini returned an empty structured response", provider="gemini")
        return result

    async def stream_text(self, prompt, temperature=0.1, max_tokens=None) -> AsyncIterator[str]:
        from google.genai import types  # noqa: PLC0415

        client = self._client()
        try:
            stream = await client.aio.models.generate_content_stream(
                model=self.model,
                contents=prompt,
                config=self._config(types, temperature, max_tokens),
            )
            async for chunk in stream:
                text = getattr(chunk, "text", "") or ""
                if text:
                    yield text
        except ProviderError:
            raise
        except Exception as exc:
            raise ProviderError(
                f"Gemini streaming failed: {redact_text(str(exc))}",
                provider="gemini",
                original=exc,
            ) from exc
        finally:
            await self._close(client)

    @staticmethod
    async def _close(client) -> None:
        # Cleanup must never mask the real result.
        with contextlib.suppress(Exception):
            await client.aio.aclose()

    def count_tokens(self, text: str) -> int:
        try:
            client = self._client()
            result = client.models.count_tokens(model=self.model, contents=text)
            return int(getattr(result, "total_tokens", 0) or 0) or max(1, len(text) // 4)
        except Exception:  # noqa: BLE001 - estimation fallback is documented behaviour
            return max(1, len(text) // 4)

    def get_provider_name(self) -> str:
        return "gemini"
