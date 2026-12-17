"""JSON parsing and validation pipeline (Task 1 Phase 6).

Stages: receive provider **text** -> extract JSON payload -> parse safely
-> Pydantic-validate -> bounded repair (at most ``max_repairs`` correction
prompts) -> domain consistency checks -> validated model or explicit
failure. No ``eval``/``exec``; retries are bounded; errors are structured
and secret-redacted. Providers that only implement ``complete_structured``
fall back to that path (backward compatibility).
"""

import json
import re
from decimal import Decimal
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from datheon.schemas.extraction_result import (
    DocumentType,
    ExtractionMetadata,
    ValidationStatus,
)
from datheon.security.secrets import redact_text

T = TypeVar("T", bound=BaseModel)

MAX_RESPONSE_CHARS = 200_000
MOCK_WARNING = "MOCK RESPONSE - not a real LLM output"


class JSONParsingError(Exception):
    """Raised when JSON parsing fails."""

    def __init__(self, message: str, raw_response: str | None = None):
        super().__init__(message)
        self.raw_response = raw_response


class ValidationErrorWithDetails(Exception):
    """Raised when Pydantic validation fails with detailed errors."""

    def __init__(self, message: str, errors: list[dict]):
        super().__init__(message)
        self.errors = errors


def extract_json_from_response(response: str) -> str:
    """Extract a JSON object from provider text (fences / surrounding prose)."""
    code_fence_pattern = r"```(?:json)?\s*(\{.*?\})\s*```"
    matches = re.findall(code_fence_pattern, response, re.DOTALL)
    if matches:
        return str(matches[-1].strip())  # Use the last match
    first_brace = response.find("{")
    last_brace = response.rfind("}")
    if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
        return response[first_brace : last_brace + 1]
    return response.strip()


def parse_json_safely(json_str: str) -> dict[str, Any]:
    """Parse JSON string safely, requiring a top-level object."""
    try:
        result = json.loads(json_str)
    except json.JSONDecodeError as e:
        raise JSONParsingError(f"Invalid JSON: {e}", json_str) from e
    if not isinstance(result, dict):
        raise JSONParsingError(
            f"Expected a JSON object, got {type(result).__name__}", json_str
        )
    return result


def validate_with_schema(
    data: dict[str, Any],
    schema_class: type[BaseModel],
) -> tuple[BaseModel | None, list[dict]]:
    """Validate data against Pydantic schema; return (model|None, errors)."""
    try:
        model = schema_class.model_validate(data)
        return model, []
    except ValidationError as e:
        errors = []
        for error in e.errors():
            errors.append(
                {
                    "field": ".".join(str(loc) for loc in error["loc"]),
                    "message": error["msg"],
                    "type": error["type"],
                    "input": error.get("input"),
                }
            )
        return None, errors


def build_repair_prompt(
    original_prompt: str,
    raw_response: str,
    errors: list[dict],
    schema_class: type[BaseModel],
) -> str:
    """Build a bounded correction prompt for one repair attempt."""
    error_lines = "\n".join(
        f"- {e.get('field', '?')}: {e.get('message', '')} (type={e.get('type', '?')})"
        for e in errors[:20]
    )
    fields = ", ".join(schema_class.model_fields)
    return (
        f"{original_prompt}\n\n"
        "REPAIR REQUEST: your previous response failed validation.\n"
        f"Validation errors:\n{error_lines}\n"
        f"Previous response (truncated):\n{raw_response[:4000]}\n"
        f"Return ONLY a corrected JSON object with exactly these fields: {fields}. "
        "Use null for absent optional fields. Do not add commentary."
    )


def _metadata(  # noqa: PLR0913 - small internal constructor helper
    provider,
    document_type: DocumentType,
    status: ValidationStatus,
    warnings: list[str],
    retry_count: int,
    usage: dict | None = None,
) -> ExtractionMetadata:
    return ExtractionMetadata(
        document_type=document_type,
        provider=provider.get_provider_name(),
        model=provider.model,
        validation_status=status,
        warnings=warnings,
        processing_duration_ms=0,
        retry_count=retry_count,
        usage=usage,
    )


async def _single_attempt(provider, prompt, schema_class, temperature):
    """One provider call + parse/validate. Returns an outcome dict.

    Keys: model (validated or None), raw (provider text or None),
    error (detail string or None), errors (validation errors, maybe []).
    """
    outcome: dict = {"model": None, "raw": None, "error": None, "errors": []}
    try:
        raw = await provider.complete_text(
            prompt, temperature=temperature, schema=schema_class
        )
    except Exception as e:  # noqa: BLE001 - classified by caller (retry/repair)
        outcome["error"] = f"provider error: {redact_text(str(e))[:300]}"
        if "does not support raw text" in str(e):
            try:
                outcome["model"] = await provider.complete_structured(
                    prompt, schema_class, temperature=temperature
                )
                outcome["error"] = None
            except Exception as structured_exc:  # noqa: BLE001
                outcome["error"] = redact_text(str(structured_exc))[:300]
        return outcome

    raw_text = "" if raw is None else str(raw)
    outcome["raw"] = raw_text
    if not raw_text.strip():
        outcome["error"] = "empty provider response"
    elif len(raw_text) > MAX_RESPONSE_CHARS:
        outcome["error"] = f"oversized provider response ({len(raw_text)} chars)"
    else:
        try:
            data = parse_json_safely(extract_json_from_response(raw_text))
        except JSONParsingError as e:
            detail = redact_text(str(e))[:300]
            outcome["error"] = f"parse error: {detail}"
            outcome["errors"] = [
                {"field": "(document)", "message": detail, "type": "json_parse"}
            ]
        else:
            model, errors = validate_with_schema(data, schema_class)
            outcome["model"] = model
            outcome["errors"] = errors
            if model is None:
                detail = "; ".join(f"{e['field']}: {e['message']}" for e in errors[:5])
                outcome["error"] = f"validation failed: {detail[:300]}"
    return outcome


async def extract_with_retry(  # noqa: PLR0913 - explicit pipeline options
    provider,
    prompt: str,
    schema_class: type[BaseModel],
    max_retries: int = 3,
    *,
    document_type: DocumentType = DocumentType.INVOICE,
    max_repairs: int = 1,
    temperature: float = 0.1,
) -> tuple[BaseModel | None, ExtractionMetadata]:
    """Extract with bounded retries + bounded repair (text-level pipeline).

    Total provider calls are at most ``max_retries + 1``; at most
    ``max_repairs`` of those are correction prompts after a parse/validation
    failure. Provider errors retry the same prompt within the same bound.
    """
    warnings: list[str] = []
    if provider.get_provider_name() == "mock":
        warnings.append(MOCK_WARNING)
    current_prompt = prompt
    repairs_used = 0
    last_detail = "no attempt made"

    for attempt in range(max_retries + 1):
        outcome = await _single_attempt(provider, current_prompt, schema_class, temperature)
        if outcome["model"] is not None:
            return outcome["model"], _metadata(
                provider, document_type, ValidationStatus.VALID,
                warnings, attempt, getattr(provider, "last_usage", None),
            )
        last_detail = outcome["error"] or "unknown failure"
        warnings.append(f"attempt {attempt}: {last_detail}")
        if outcome["raw"] and repairs_used < max_repairs and outcome["errors"]:
            repairs_used += 1
            current_prompt = build_repair_prompt(
                prompt, outcome["raw"], outcome["errors"], schema_class
            )
        else:
            current_prompt = prompt

    warnings.append(f"extraction failed after {max_retries + 1} attempts: {last_detail[:300]}")
    return None, _metadata(
        provider, document_type, ValidationStatus.INVALID, warnings, max_retries,
        getattr(provider, "last_usage", None),
    )


def validate_invoice_consistency(invoice) -> list[str]:
    """Domain consistency warnings for an extracted invoice (values untouched)."""
    warnings: list[str] = []
    line_total = sum((item.amount for item in invoice.line_items), Decimal("0"))
    if abs(invoice.subtotal - line_total) > Decimal("0.02"):
        warnings.append(
            f"Subtotal {invoice.subtotal} != sum of line items {line_total} "
            "(extracted values preserved)"
        )
    expected_total = invoice.subtotal + invoice.tax - invoice.discount
    if abs(invoice.total - expected_total) > Decimal("0.02"):
        warnings.append(
            f"Total {invoice.total} != subtotal + tax - discount {expected_total} "
            "(extracted values preserved)"
        )
    return warnings


def _year_of(text: str | None) -> int | None:
    if not text:
        return None
    match = re.search(r"\b(19|20)\d{2}\b", text)
    return int(match.group(0)) if match else None


def validate_resume_consistency(resume) -> list[str]:
    """Domain consistency warnings for an extracted resume (values untouched)."""
    warnings: list[str] = []
    if resume.email is None:
        warnings.append("email not present in document (recorded as null)")
    if resume.phone is None:
        warnings.append("phone not present in document (recorded as null)")
    spans = []
    for exp in resume.experience:
        start, end = _year_of(exp.start), _year_of(exp.end)
        if exp.end and exp.end.strip().lower() in {"present", "current", "now"}:
            end = 9999
        if start is not None and end is not None:
            spans.append((start, end, exp.title))
    for i in range(len(spans)):
        for j in range(i + 1, len(spans)):
            if spans[i][0] < spans[j][1] and spans[j][0] < spans[i][1]:
                warnings.append(
                    f"possibly overlapping employment: '{spans[i][2]}' and '{spans[j][2]}' "
                    "(verify manually; concurrent roles are possible)"
                )
    return warnings
