"""Deterministic mock LLM provider for offline tests.

Mock outputs are ALWAYS labelled as mock (``is_mock=True`` and a ``[MOCK]``
marker in streamed text) so they can never be mistaken for genuine
LLM responses.

Scenarios (``scenario=...``) deterministically simulate provider failure
modes for pipeline testing: valid JSON, fenced JSON, malformed JSON,
missing fields, wrong types, unexpected fields, empty response, provider
error, and timeout. Every scenario is labelled mock in results metadata.
"""

import json
from datetime import date
from decimal import Decimal
from types import NoneType, UnionType
from typing import Any, Union, get_args, get_origin

from pydantic import BaseModel

from .base import AbstractProvider, ProviderError

SCENARIOS = {
    "valid",
    "fenced_valid",
    "malformed_json",
    "missing_fields",
    "wrong_types",
    "extra_fields",
    "empty_response",
    "provider_error",
    "timeout",
}


def _unwrap_optional(annotation: Any) -> Any:
    """Return the non-None arg of ``X | None`` (or the annotation itself)."""
    if get_origin(annotation) in (Union, UnionType):
        args = [a for a in get_args(annotation) if a is not NoneType]
        if len(args) == 1:
            return args[0]
    return annotation


_SCALAR_VALUES = {
    Decimal: lambda: Decimal("10.00"),
    date: lambda: date(2026, 1, 15),
    int: lambda: 1,
    float: lambda: 0.0,
    bool: lambda: True,
}

_STR_HEURISTICS = {
    "email": "mock@example.com",
    "currency": "USD",
    "invoice_number": "INV-001",
}


def _value_for(name: str, annotation: Any) -> Any:
    """Deterministic valid value for a schema field (recursive for models)."""
    ann = _unwrap_optional(annotation)
    if get_origin(ann) is list:
        item_args = get_args(ann)
        item_type = item_args[0] if item_args else str
        if isinstance(item_type, type) and issubclass(item_type, BaseModel):
            return [_payload_for_model(item_type)]
        return ["mock-value"]
    if isinstance(ann, type) and issubclass(ann, BaseModel):
        return _payload_for_model(ann)
    if ann in _SCALAR_VALUES:
        return _SCALAR_VALUES[ann]()
    # str (and fallback): a few validity-critical name heuristics only.
    return _STR_HEURISTICS.get(name, "2026-01-15" if name.endswith("date") else "Mock value")


def _payload_for_model(schema: type[BaseModel]) -> dict[str, Any]:
    """Build a minimal valid payload from *required* schema fields only."""
    payload: dict[str, Any] = {}
    for name, field in schema.model_fields.items():
        if not field.is_required():
            continue  # let Pydantic apply declared defaults / None for optionals
        payload[name] = _value_for(name, field.annotation)
    return payload


class MockProvider(AbstractProvider[BaseModel]):
    """Canned-response provider. No network, no API key, fully deterministic."""

    is_mock = True

    # Class-level registry (kept for backward compatibility with earlier
    # Task 1 CLI wiring; prefer instance-level ``register_canned``).
    _class_canned: dict[str, dict[str, Any]] = {}

    def __init__(
        self,
        model: str = "mock-deterministic",
        canned: dict[str, dict[str, Any]] | None = None,
        scenario: str = "valid",
        raw_text: str | None = None,
    ):
        super().__init__(model=model, api_key=None)
        if scenario not in SCENARIOS:
            raise ValueError(f"Unknown mock scenario {scenario!r}; expected one of {sorted(SCENARIOS)}")
        self.scenario = scenario
        self._raw_text = raw_text
        self._canned: dict[str, dict[str, Any]] = dict(canned or {})
        self.calls: list[dict[str, Any]] = []

    @classmethod
    def register_canned_class(cls, schema_name: str, payload: dict[str, Any]) -> None:
        """Register a canned payload for a schema name (class-level, deprecated)."""
        cls._class_canned[schema_name] = payload

    @classmethod
    def clear_canned_class(cls) -> None:
        cls._class_canned.clear()

    def register_canned(self, schema_name: str, payload: dict[str, Any]) -> None:
        """Register a canned JSON payload for a schema class name (instance-level)."""
        self._canned[schema_name] = payload

    @staticmethod
    def default_payload(schema: type[BaseModel]) -> dict[str, Any]:
        """Deterministic schema-valid payload (all values clearly mock)."""
        return _payload_for_model(schema)

    def _base_payload(self, schema: type[BaseModel]) -> dict[str, Any]:
        if schema.__name__ in self._canned:
            return dict(self._canned[schema.__name__])
        if schema.__name__ in self._class_canned:
            return dict(self._class_canned[schema.__name__])
        return _payload_for_model(schema)

    def _raise_for_failure_scenario(self) -> None:
        if self.scenario == "provider_error":
            raise ProviderError("Mock provider error (simulated)", provider=self.get_provider_name())
        if self.scenario == "timeout":
            raise ProviderError("Mock provider timeout (simulated)", provider=self.get_provider_name())

    def _payload_scenario_text(self, schema: type[BaseModel]) -> str:
        payload = self._base_payload(schema)
        if self.scenario == "wrong_types":
            payload = dict(payload)
            for key in ("total", "quantity", "email", "unit_price"):
                if key in payload:
                    payload[key] = "many"
                    break
            else:
                payload["full_name"] = 123
        elif self.scenario == "extra_fields":
            payload = dict(payload, hallucinated_field="mock-injected")
        text = json.dumps(payload, default=str)
        return f"```json\n{text}\n```" if self.scenario == "fenced_valid" else text

    def _scenario_text(self, schema: type[BaseModel]) -> str:
        self._raise_for_failure_scenario()
        fixed = {
            "empty_response": "",
            "malformed_json": "{not valid json",
            "missing_fields": "{}",
        }
        if self._raw_text is not None:
            return self._raw_text
        if self.scenario in fixed:
            return fixed[self.scenario]
        return self._payload_scenario_text(schema)

    async def complete_text(self, prompt, temperature=0.1, max_tokens=None, schema=None):  # noqa: ARG002
        self.calls.append({"schema": schema.__name__ if schema else None, "prompt": str(prompt)[:200]})
        if schema is None:
            # No schema hint: fixed-text scenarios don't need one; for the
            # payload scenarios use the first registered canned schema, or
            # fall back to Invoice (documented mock-only behaviour).
            if self._canned:
                schema_name = next(iter(self._canned))
            elif self._class_canned:
                schema_name = next(iter(self._class_canned))
            else:
                schema_name = "Invoice"
            from datheon.schemas.invoice import Invoice  # noqa: PLC0415
            from datheon.schemas.resume import Resume  # noqa: PLC0415

            schema = Resume if schema_name == "Resume" else Invoice
        return self._scenario_text(schema)

    async def complete_structured(self, prompt, schema, temperature=0.1, max_tokens=None):  # noqa: ARG002
        self.calls.append({"schema": schema.__name__, "prompt": str(prompt)[:200]})
        # Import here to keep module import graph simple (pipeline slice).
        from datheon.utils.json_parser import (  # noqa: PLC0415
            extract_json_from_response,
            parse_json_safely,
        )

        try:
            text = self._scenario_text(schema)
            data = parse_json_safely(extract_json_from_response(text))
            return schema.model_validate(data)
        except ProviderError:
            raise
        except Exception as exc:
            raise ProviderError(
                f"Mock payload failed validation for {schema.__name__}: {exc}",
                provider=self.get_provider_name(),
                original=exc,
            ) from exc

    async def stream_text(self, prompt, temperature=0.1, max_tokens=None):  # noqa: ARG002
        self.calls.append({"schema": None, "prompt": str(prompt)[:200]})
        text = f"[MOCK RESPONSE - not a real LLM output] I received: {str(prompt).strip()[:160]}"
        for word in text.split(" "):
            yield word + " "

    def count_tokens(self, text: str) -> int:
        return max(1, len(text) // 4)

    def get_provider_name(self) -> str:
        return "mock"
