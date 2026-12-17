"""Extraction service (Task 1 Phase 7).

Orchestrates: input loading/normalization -> prompt construction (genuine
LangChain when available, labelled fallback otherwise) -> provider call ->
text-level parse/validate/bounded-repair pipeline -> consistency warnings
-> ``ExtractionResult`` (optionally exported inside ``PERMITTED_DIRS``).

The service is independent of the CLI/frontend so future Task 4 UI work can
consume ``ExtractionConfig``/``ExtractionResult`` without rewriting it.
Document text is never executed: injection-like phrases only add warnings.
"""

import asyncio
import time
from dataclasses import dataclass

from pydantic import BaseModel

from datheon.config.settings import Settings, get_settings
from datheon.ingestion import create_input_processor
from datheon.prompts.langchain_prompts import get_prompt_bundle
from datheon.prompts.templates import PromptStrategy
from datheon.providers.factory import get_provider
from datheon.schemas.extraction_result import (
    DocumentType,
    ExtractionMetadata,
    ExtractionResult,
    ValidationStatus,
)
from datheon.schemas.invoice import Invoice
from datheon.schemas.resume import Resume
from datheon.security.injection import find_injection_matches
from datheon.security.paths import is_within_permitted
from datheon.utils.json_parser import (
    extract_with_retry,
    validate_invoice_consistency,
    validate_resume_consistency,
)

_DOCUMENT_TYPES: dict[str, DocumentType] = {
    "invoice": DocumentType.INVOICE,
    "resume": DocumentType.RESUME,
}
_SCHEMA_CLASSES: dict[str, type[BaseModel]] = {"invoice": Invoice, "resume": Resume}
_PROVIDERS = {"mock", "gemini", "openai", "nvidia"}
_STRATEGIES = {"zero_shot", "few_shot"}


@dataclass
class ExtractionConfig:
    """Configuration for one extraction run."""

    document_type: str  # "invoice" | "resume"
    provider: str = "mock"  # "mock" | "gemini" | "openai"
    model: str | None = None
    prompt_strategy: str = "few_shot"  # "zero_shot" | "few_shot"
    max_retries: int = 3
    max_repairs: int = 1
    mock_scenario: str = "valid"  # only used when provider == "mock"
    mock_canned: dict | None = None  # ORACLE/plumbing only: canned payload for the mock; never genuine evidence
    output_path: str | None = None
    input_source: str | None = None  # file path (is_file) or direct text
    is_file: bool = False

    def __post_init__(self) -> None:
        if self.document_type not in _DOCUMENT_TYPES:
            raise ValueError(
                f"Unknown document type {self.document_type!r}; expected invoice|resume"
            )
        if self.provider not in _PROVIDERS:
            raise ValueError(f"Unknown provider {self.provider!r}; expected mock|gemini|openai")
        if self.prompt_strategy not in _STRATEGIES:
            raise ValueError(
                f"Unknown prompt strategy {self.prompt_strategy!r}; expected zero_shot|few_shot"
            )
        if not 0 <= self.max_retries <= 5:
            raise ValueError("max_retries must be between 0 and 5 (bounded retries)")
        if not 0 <= self.max_repairs <= 2:
            raise ValueError("max_repairs must be between 0 and 2 (bounded repair)")


class ExtractionService:
    """Reusable extraction workflow (no CLI/frontend coupling)."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self.input_processor = create_input_processor(self.settings)

    def _load_input(self, config: ExtractionConfig) -> str:
        if not config.input_source:
            raise ValueError("No input source provided (set input_source)")
        if config.is_file:
            return self.input_processor.load_file(config.input_source)
        return self.input_processor.load_text(config.input_source)

    @staticmethod
    def _injection_warning(text: str) -> str | None:
        hits = find_injection_matches(text)
        if not hits:
            return None
        return (
            "document contains instruction-like text; treated strictly as data "
            f"({len(hits)} heuristic match(es), not proof of injection)"
        )

    @staticmethod
    def _consistency_warnings(config: ExtractionConfig, data) -> list[str]:
        if config.document_type == "invoice":
            return validate_invoice_consistency(data)
        return validate_resume_consistency(data)

    @staticmethod
    def _status_for(data, warnings: list[str]) -> ValidationStatus:
        if data is None:
            return ValidationStatus.INVALID
        return ValidationStatus.VALID_WITH_WARNINGS if warnings else ValidationStatus.VALID

    def _export(self, config: ExtractionConfig, result: ExtractionResult) -> None:
        if not config.output_path:
            return
        if not is_within_permitted(config.output_path, self.settings.PERMITTED_DIRS):
            raise PermissionError(
                "Output path is outside PERMITTED_DIRS; "
                f"permitted: {[str(p) for p in self.settings.PERMITTED_DIRS]}"
            )
        result.to_json_file(config.output_path)

    async def extract(self, config: ExtractionConfig) -> ExtractionResult:
        """Run the full pipeline and return a result (data=None on failure).

        Raises:
            ValueError: invalid config, unreadable/empty input.
            PermissionError: input/output path outside ``PERMITTED_DIRS``.
            ProviderError: live provider unavailable (missing key/SDK).
        """
        start = time.time()
        input_text = self._load_input(config)
        warnings: list[str] = []
        injection_warning = self._injection_warning(input_text)
        if injection_warning:
            warnings.append(injection_warning)

        strategy: PromptStrategy = config.prompt_strategy  # type: ignore[assignment]
        bundle = get_prompt_bundle(
            config.document_type, input_text, strategy=strategy, include_schema=True
        )
        schema_name = _SCHEMA_CLASSES[config.document_type].__name__
        provider = get_provider(
            provider=config.provider,
            mock=config.provider == "mock",
            settings=self.settings,
            model=config.model,
            mock_scenario=config.mock_scenario,
            mock_canned=({schema_name: config.mock_canned} if config.mock_canned else None),
        )

        document_type = _DOCUMENT_TYPES[config.document_type]
        data, meta = await extract_with_retry(
            provider=provider,
            prompt=bundle.text,
            schema_class=_SCHEMA_CLASSES[config.document_type],
            max_retries=config.max_retries,
            document_type=document_type,
            max_repairs=config.max_repairs,
        )
        warnings.extend(meta.warnings)
        if data is not None:
            warnings.extend(self._consistency_warnings(config, data))

        usage: dict = dict(meta.usage or {})
        usage["prompt_version"] = bundle.version
        usage["prompt_engine"] = bundle.engine
        final_metadata = ExtractionMetadata(
            document_type=document_type,
            provider=meta.provider,
            model=meta.model,
            validation_status=self._status_for(data, warnings),
            warnings=warnings,
            processing_duration_ms=int((time.time() - start) * 1000),
            retry_count=meta.retry_count,
            schema_version=meta.schema_version,
            evidence_references=list(meta.evidence_references),
            usage=usage,
        )
        # The pipeline returns an instance of the requested schema class;
        # narrow honestly for the typed result contract.
        result_data: Invoice | Resume | None = (
            data if isinstance(data, (Invoice, Resume)) else None
        )
        result = ExtractionResult(
            document_type=document_type, data=result_data, metadata=final_metadata
        )
        self._export(config, result)
        return result

    def extract_sync(self, config: ExtractionConfig) -> ExtractionResult:
        """Synchronous wrapper for :meth:`extract`."""
        return asyncio.run(self.extract(config))


def create_extraction_service(settings: Settings | None = None) -> ExtractionService:
    """Factory function to create an ExtractionService."""
    return ExtractionService(settings)
