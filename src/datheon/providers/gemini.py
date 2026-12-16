"""Google Gemini provider adapter (lazy SDK import).

The ``google-generativeai`` SDK is imported inside methods so that the
foundation (config/mock/tests) works on machines where the SDK is not
installed (e.g. Python 3.14 without grpcio wheels). A missing SDK or
missing API key raises a clear ``ProviderError`` — never a fake success.
"""

import json
from collections.abc import AsyncIterator

from .base import AbstractProvider, ProviderError


class GeminiProvider(AbstractProvider):
    """Gemini structured + streaming completion via google-generativeai."""

    is_mock = False

    def __init__(self, model: str, api_key: str | None = None, **kwargs):
        super().__init__(model=model, api_key=api_key, **kwargs)
        if not api_key:
            raise ProviderError(
                "GEMINI_API_KEY is not set. Get a free key at "
                "https://aistudio.google.com/apikey and put it in .env",
                provider="gemini",
            )

    def _import_genai(self):
        try:
            import google.generativeai as genai  # noqa: PLC0415  (deliberate lazy SDK import)
        except ImportError as exc:
            raise ProviderError(
                "google-generativeai SDK is not installed in this environment. "
                "Install it into a compatible Python (3.12 recommended) env: "
                "pip install google-generativeai==0.8.6",
                provider="gemini",
                original=exc,
            ) from exc
        genai.configure(api_key=self.api_key)
        return genai

    async def complete_structured(self, prompt, schema, temperature=0.1, max_tokens=None):  # type: ignore[override]
        genai = self._import_genai()
        model = genai.GenerativeModel(
            model_name=self.model,
            generation_config={
                "temperature": temperature,
                "max_output_tokens": max_tokens or 4096,
                "response_mime_type": "application/json",
            },
        )
        full_prompt = (
            prompt
            + "\n\nRespond with ONLY valid JSON matching this JSON schema:\n"
            + json.dumps(schema.model_json_schema())
        )
        try:
            response = await model.generate_content_async(full_prompt)
            return schema.model_validate_json(response.text)
        except Exception as exc:
            raise ProviderError(
                f"Gemini structured completion failed: {exc}",
                provider="gemini",
                original=exc,
            ) from exc

    async def stream_text(self, prompt, temperature=0.1, max_tokens=None) -> AsyncIterator[str]:
        genai = self._import_genai()
        model = genai.GenerativeModel(
            model_name=self.model,
            generation_config={"temperature": temperature, "max_output_tokens": max_tokens or 4096},
        )
        response = await model.generate_content_async(prompt, stream=True)
        async for chunk in response:
            text = getattr(chunk, "text", "") or ""
            if text:
                yield text

    def count_tokens(self, text: str) -> int:
        return max(1, len(text) // 4)

    def get_provider_name(self) -> str:
        return "gemini"
