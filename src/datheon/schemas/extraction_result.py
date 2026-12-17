"""Shared extraction result with metadata (Task 1)."""

import json
from enum import StrEnum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, field_validator

from datheon.schemas.invoice import Invoice
from datheon.schemas.resume import Resume


class DocumentType(StrEnum):
    INVOICE = "invoice"
    RESUME = "resume"


class ValidationStatus(StrEnum):
    VALID = "valid"
    VALID_WITH_WARNINGS = "valid_with_warnings"
    INVALID = "invalid"


class ExtractionMetadata(BaseModel):
    """Metadata about the extraction process."""

    document_type: DocumentType
    provider: str
    model: str
    validation_status: ValidationStatus
    warnings: list[str] = Field(default_factory=list)
    processing_duration_ms: int = Field(default=0, ge=0, description="Total processing time in milliseconds")
    retry_count: int = Field(default=0, ge=0, description="Number of retries attempted")
    schema_version: str = Field(default="1.0", description="Schema version used for validation")
    evidence_references: list[str] = Field(default_factory=list, description="References to source text spans")
    usage: dict[str, Any] | None = Field(default=None, description="Token usage if provided by provider")

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, v: str) -> str:
        allowed = {"gemini", "openai", "mock", "nvidia"}
        if v not in allowed:
            raise ValueError(f"Provider must be one of {allowed}")
        return v


class ExtractionResult(BaseModel):
    """Complete extraction result with metadata."""

    document_type: DocumentType
    data: Invoice | Resume | None  # None when extraction failed validation
    metadata: ExtractionMetadata

    def model_dump_json(self, **kwargs) -> str:
        return super().model_dump_json(**kwargs)

    def to_json_file(self, path: str) -> None:
        """Write result to JSON file with pretty formatting.

        Callers handling untrusted paths must validate containment first
        (the extraction service does, via ``PERMITTED_DIRS``).
        """
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8") as f:
            json.dump(self.model_dump(mode="json"), f, indent=2, ensure_ascii=False)


def create_mock_metadata(
    document_type: DocumentType,
    provider: str = "mock",
    model: str = "mock-deterministic",
    warnings: list[str] | None = None,
) -> ExtractionMetadata:
    """Create metadata for mock extractions."""
    return ExtractionMetadata(
        document_type=document_type,
        provider=provider,
        model=model,
        validation_status=ValidationStatus.VALID,
        warnings=warnings or ["MOCK RESPONSE - not a real LLM output"],
        processing_duration_ms=0,
        retry_count=0,
        schema_version="1.0",
    )
