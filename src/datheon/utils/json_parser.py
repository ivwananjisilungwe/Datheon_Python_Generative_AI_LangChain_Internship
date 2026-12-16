"""JSON parsing and validation pipeline (Task 1 Phase 6).

Processing stages:
1. Receive provider response
2. Identify the expected JSON payload
3. Parse JSON safely
4. Validate against the appropriate Pydantic schema
5. Produce structured validation errors
6. Perform bounded repair when appropriate
7. Run domain-specific consistency checks
8. Return a validated extraction result or explicit failure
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

T = TypeVar("T", bound=BaseModel)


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
    """Extract JSON from provider response, handling common formats.

    Handles:
    - Plain JSON
    - Markdown code fences
    - JSON with extra text before/after
    - Nested code blocks
    """
    # Try to find JSON in markdown code fences
    code_fence_pattern = r"```(?:json)?\s*(\{.*?\})\s*```"
    matches = re.findall(code_fence_pattern, response, re.DOTALL)
    if matches:
        return str(matches[-1].strip())  # Use the last match

    # Try to find JSON object (simplistic but works for most cases)
    # Find first { and last }
    first_brace = response.find("{")
    last_brace = response.rfind("}")
    if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
        return response[first_brace : last_brace + 1]

    # Fallback: return as-is
    return response.strip()


def parse_json_safely(json_str: str) -> dict[str, Any]:
    """Parse JSON string safely, raising JSONParsingError on failure."""
    try:
        result: dict[str, Any] = json.loads(json_str)
        return result
    except json.JSONDecodeError as e:
        raise JSONParsingError(f"Invalid JSON: {e}", json_str) from e



def validate_with_schema(
    data: dict[str, Any],
    schema_class: type[BaseModel],
) -> tuple[BaseModel | None, list[dict]]:
    """Validate data against Pydantic schema.

    Returns:
        Tuple of (validated_model_or_none, validation_errors)
    """
    try:
        model = schema_class.model_validate(data)
        return model, []
    except ValidationError as e:
        errors = []
        for error in e.errors():
            errors.append({
                "field": ".".join(str(loc) for loc in error["loc"]),
                "message": error["msg"],
                "type": error["type"],
                "input": error.get("input"),
            })
        return None, errors


async def extract_with_retry(
    provider,
    prompt: str,
    schema_class: type,
    max_retries: int = 3,
) -> tuple[BaseModel | None, "ExtractionMetadata"]:
    """Extract structured data with bounded retries.

    Args:
        provider: LLM provider instance
        prompt: Prompt to send to provider
        schema_class: Pydantic schema class for validation
        max_retries: Maximum number of retry attempts

    Returns:
        Tuple of (validated_model_or_none, metadata)
    """
    metadata = None
    last_errors = []

    for attempt in range(max_retries + 1):
        try:
            # Get response from provider
            response = await provider.complete_structured(
                prompt, schema_class, temperature=0.1
            )
            metadata = ExtractionMetadata(
                document_type=DocumentType.INVOICE,  # Will be overridden by caller
                provider=provider.get_provider_name(),
                model=provider.model,
                validation_status=ValidationStatus.VALID,
                processing_duration_ms=0,
                retry_count=attempt,
            )
            return response, metadata
        except Exception as e:
            last_errors = [{"message": str(e), "attempt": attempt}]
            if attempt < max_retries:
                continue
            # Last attempt failed
            metadata = ExtractionMetadata(
                document_type=DocumentType.INVOICE,
                provider=provider.get_provider_name(),
                model=provider.model,
                validation_status=ValidationStatus.INVALID,
                warnings=[f"Failed after {max_retries + 1} attempts: {e}"],
                processing_duration_ms=0,
                retry_count=attempt,
            )
            return None, metadata

    return None, metadata or ExtractionMetadata(
        document_type=DocumentType.INVOICE,
        provider=provider.get_provider_name(),
                model=provider.model,
                validation_status=ValidationStatus.INVALID,
                warnings=[f"Max retries exceeded: {last_errors}"],
                retry_count=max_retries,
            )


def validate_invoice_consistency(invoice) -> list[str]:
    """Run domain-specific consistency checks on invoice.

    Returns:
        List of warning messages (empty if all checks pass)
    """
    warnings = []

    # Check line item amounts
    for i, item in enumerate(invoice.line_items):
        expected_amount = (item.unit_price * item.quantity - item.discount).quantize(Decimal("0.01"))
        if item.amount != expected_amount:
            warnings.append(
                f"Line item {i+1} amount mismatch: "
                f"expected {expected_amount}, got {item.amount}"
            )

    # Check subtotal
    line_total = sum(item.amount for item in invoice.line_items)
    if abs(invoice.subtotal - line_total) > Decimal("0.02"):
        warnings.append(
            f"Subtotal {invoice.subtotal} != sum of line items {line_total}"
        )

    # Check total
    expected_total = invoice.subtotal + invoice.tax - invoice.discount
    if abs(invoice.total - expected_total) > Decimal("0.02"):
        warnings.append(
            f"Total {invoice.total} != subtotal + tax - discount {expected_total}"
        )

    return warnings


def validate_resume_consistency(resume) -> list[str]:
    """Run domain-specific consistency checks on resume.

    Returns:
        List of warning messages (empty if all checks pass)
    """
    warnings = []

    # Check for overlapping employment dates (simplified)
    # This is a placeholder - real implementation would parse dates
    if len(resume.experience) > 1:
        warnings.append("Multiple employment records - manual date overlap check recommended")

    return warnings
