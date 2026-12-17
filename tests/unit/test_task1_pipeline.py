"""Task 1 parse/validate/repair pipeline + extraction service tests."""

import asyncio
import json

import pytest

from datheon.config.settings import Settings
from datheon.providers.mock import MockProvider
from datheon.schemas.extraction_result import ValidationStatus
from datheon.schemas.invoice import Invoice
from datheon.services.extraction import ExtractionConfig, ExtractionService
from datheon.utils.json_parser import (
    JSONParsingError,
    extract_json_from_response,
    extract_with_retry,
    parse_json_safely,
)

VALID_INVOICE_JSON = json.dumps(
    {
        "supplier_name": "ACME Ltd",
        "invoice_number": "1042",
        "invoice_date": "2026-01-05",
        "currency": "USD",
        "line_items": [{"description": "Widgets", "quantity": 2, "unit_price": "10.00"}],
        "subtotal": "20.00",
        "tax": "0.00",
        "discount": "0.00",
        "total": "20.00",
    }
)


class SequenceProvider:
    """Stub provider returning queued raw texts (repair-path test double)."""

    is_mock = False

    def __init__(self, texts):
        self._texts = list(texts)
        self.model = "stub-seq"
        self.last_usage = None
        self.prompts: list[str] = []

    async def complete_text(self, prompt, temperature=0.1, max_tokens=None, schema=None):  # noqa: ARG002
        self.prompts.append(prompt)
        return self._texts.pop(0) if len(self._texts) > 1 else self._texts[0]

    def get_provider_name(self):
        return "mock"


def run(coro):
    return asyncio.run(coro)


@pytest.mark.unit
def test_extract_json_handles_fences_and_prose():
    assert extract_json_from_response('```json\n{"a": 1}\n```') == '{"a": 1}'
    assert extract_json_from_response('Here you go: {"a": 1} done') == '{"a": 1}'
    assert parse_json_safely('{"a": 1}') == {"a": 1}
    with pytest.raises(JSONParsingError):
        parse_json_safely("[1, 2]")


@pytest.mark.unit
@pytest.mark.mock
def test_pipeline_mock_valid_and_fenced():
    for scenario in ("valid", "fenced_valid"):
        provider = MockProvider(scenario=scenario)
        model, meta = run(extract_with_retry(provider, "extract", Invoice, max_retries=1))
        assert isinstance(model, Invoice)
        assert meta.retry_count == 0
        assert any("MOCK" in w for w in meta.warnings)


@pytest.mark.unit
@pytest.mark.mock
def test_pipeline_bounded_retries_on_malformed():
    provider = MockProvider(scenario="malformed_json")
    model, meta = run(
        extract_with_retry(provider, "extract", Invoice, max_retries=1, max_repairs=1)
    )
    assert model is None
    assert meta.validation_status == ValidationStatus.INVALID
    assert len(provider.calls) <= 3  # initial + bounded retries, never unbounded


@pytest.mark.unit
def test_pipeline_repair_recovers_with_corrected_prompt():
    provider = SequenceProvider(["{bad json", VALID_INVOICE_JSON])
    model, meta = run(
        extract_with_retry(provider, "extract", Invoice, max_retries=2, max_repairs=1)
    )
    assert isinstance(model, Invoice)
    assert meta.retry_count == 1
    assert "REPAIR REQUEST" in provider.prompts[1]


@pytest.mark.unit
@pytest.mark.mock
def test_pipeline_provider_error_scenario_invalid():
    provider = MockProvider(scenario="provider_error")
    model, meta = run(extract_with_retry(provider, "extract", Invoice, max_retries=1))
    assert model is None
    assert meta.validation_status == ValidationStatus.INVALID


def _service(tmp_path):
    settings = Settings(_env_file=None, PERMITTED_DIRS=[tmp_path])
    return ExtractionService(settings=settings)


@pytest.mark.unit
@pytest.mark.mock
def test_service_file_and_direct_text(tmp_path):
    service = _service(tmp_path)
    doc = tmp_path / "inv.txt"
    doc.write_text("Invoice text\r\nTotal 20.00", encoding="utf-8")
    result = run(
        service.extract(
            ExtractionConfig(
                document_type="invoice", provider="mock",
                input_source=str(doc), is_file=True,
            )
        )
    )
    assert isinstance(result.data, Invoice)
    assert result.metadata.provider == "mock"
    assert result.metadata.usage["prompt_engine"] in {"langchain", "fallback-python"}
    assert result.metadata.usage["prompt_version"].startswith("task1-prompt-v")

    direct = run(
        service.extract(
            ExtractionConfig(
                document_type="invoice", provider="mock",
                input_source="Direct invoice text", is_file=False,
            )
        )
    )
    assert direct.data is not None


@pytest.mark.unit
def test_service_rejects_bad_config_and_unsafe_output(tmp_path):
    with pytest.raises(ValueError):
        ExtractionConfig(document_type="receipt")
    with pytest.raises(ValueError):
        ExtractionConfig(document_type="invoice", max_retries=99)

    service = _service(tmp_path)
    with pytest.raises(PermissionError):
        run(
            service.extract(
                ExtractionConfig(
                    document_type="invoice", provider="mock",
                    input_source="text", is_file=False,
                    output_path=str(tmp_path.parent / "evil.json"),
                )
            )
        )
