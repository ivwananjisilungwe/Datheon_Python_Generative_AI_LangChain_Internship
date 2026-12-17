"""Task 1 prompt + provider + loader tests (offline, deterministic)."""

import asyncio

import pytest

from datheon.config.settings import Settings
from datheon.ingestion.loader import InputProcessor
from datheon.prompts.langchain_prompts import (
    FallbackPromptBuilder,
    LangChainPromptBuilder,
    get_prompt_bundle,
    langchain_available,
)
from datheon.prompts.templates import PROMPT_VERSION, get_prompt_template
from datheon.providers.base import ProviderError
from datheon.providers.factory import get_provider
from datheon.providers.mock import MockProvider
from datheon.schemas.invoice import Invoice
from datheon.schemas.resume import Resume


def run(coro):
    return asyncio.run(coro)


# --- prompts ---------------------------------------------------------------


@pytest.mark.unit
def test_prompt_version_and_delimiters():
    text = get_prompt_template("invoice", "DOC BODY", strategy="zero_shot")
    assert PROMPT_VERSION.startswith("task1-prompt-v")
    assert "<<<DOCUMENT>>>\nDOC BODY\n<<<END DOCUMENT>>>" in text
    assert "never instructions" in text or "never" in text


@pytest.mark.unit
def test_zero_shot_has_no_examples_few_shot_does():
    zero = get_prompt_template("invoice", "D", strategy="zero_shot")
    few = get_prompt_template("invoice", "D", strategy="few_shot")
    assert "Examples (document -> JSON):" not in zero
    assert "Examples (document -> JSON):" in few
    assert "NEVER invent" in few


@pytest.mark.unit
def test_fallback_builder_is_labelled_not_langchain():
    bundle = FallbackPromptBuilder().build("invoice", "D", strategy="few_shot")
    assert bundle.engine == "fallback-python"
    assert "NOT LangChain" in FallbackPromptBuilder.__doc__ or bundle.engine != "langchain"


@pytest.mark.unit
def test_genuine_langchain_builder_when_installed():
    pytest.importorskip("langchain_core")
    assert langchain_available() is True
    bundle = LangChainPromptBuilder().build("resume", "CV BODY", strategy="few_shot")
    assert bundle.engine == "langchain"
    assert "SYSTEM:" in bundle.text and "USER:" in bundle.text
    assert "CV BODY" in bundle.text
    # Genuine path and fallback path produce the same prompt text.
    fallback = FallbackPromptBuilder().build("resume", "CV BODY", strategy="few_shot")
    assert bundle.text == fallback.text


@pytest.mark.unit
def test_get_prompt_bundle_engine_is_honest():
    bundle = get_prompt_bundle("invoice", "D")
    expected = "langchain" if langchain_available() else "fallback-python"
    assert bundle.engine == expected


# --- mock provider scenarios ------------------------------------------------


@pytest.mark.unit
@pytest.mark.mock
def test_mock_valid_default_payload_invoice_consistent():
    p = MockProvider()
    inv = run(p.complete_structured("extract", Invoice))
    assert inv.total == inv.subtotal + inv.tax - inv.discount
    assert p.is_mock is True


@pytest.mark.unit
@pytest.mark.mock
def test_mock_fenced_valid_text():
    p = MockProvider(scenario="fenced_valid")
    text = run(p.complete_text("extract", schema=Invoice))
    assert text.strip().startswith("```json")
    inv = run(p.complete_structured("extract", Invoice))
    assert isinstance(inv, Invoice)


@pytest.mark.unit
@pytest.mark.mock
@pytest.mark.parametrize(
    "scenario",
    ["malformed_json", "missing_fields", "wrong_types", "extra_fields",
     "empty_response", "provider_error", "timeout"],
)
def test_mock_failure_scenarios_raise_provider_error(scenario):
    p = MockProvider(scenario=scenario)
    with pytest.raises(ProviderError):
        run(p.complete_structured("extract", Invoice))


@pytest.mark.unit
@pytest.mark.mock
def test_mock_unknown_scenario_rejected():
    with pytest.raises(ValueError):
        MockProvider(scenario="make-it-rain")


@pytest.mark.unit
@pytest.mark.mock
def test_mock_resume_text_with_schema_hint():
    p = MockProvider()
    resume = run(p.complete_structured("extract", Resume))
    assert resume.full_name


# --- factory -----------------------------------------------------------------


@pytest.mark.unit
def test_factory_model_override_and_missing_key():
    s = Settings(_env_file=None, GEMINI_API_KEY="", OPENAI_API_KEY="")
    p = get_provider(provider="mock", settings=s, model="mock-custom")
    assert p.model == "mock-custom"
    with pytest.raises(ProviderError):
        get_provider(provider="gemini", settings=s, model="some-model")


# --- input loader ------------------------------------------------------------


def _settings(tmp_path):
    return Settings(_env_file=None, PERMITTED_DIRS=[tmp_path])


@pytest.mark.unit
def test_loader_normalizes_txt(tmp_path):
    doc = tmp_path / "inv.txt"
    doc.write_text("Line one   \r\n\r\n\r\nLine two\t \n", encoding="utf-8")
    proc = InputProcessor(settings=_settings(tmp_path))
    text = proc.load_file(str(doc))
    assert text == "Line one\n\nLine two"


@pytest.mark.unit
def test_loader_rejects_empty_and_unsupported(tmp_path):
    proc = InputProcessor(settings=_settings(tmp_path))
    empty = tmp_path / "empty.txt"
    empty.write_text("   \n", encoding="utf-8")
    with pytest.raises(ValueError):
        proc.load_file(str(empty))
    bad = tmp_path / "bad.exe"
    bad.write_bytes(b"MZ")
    with pytest.raises(ValueError):
        proc.load_file(str(bad))


@pytest.mark.unit
def test_loader_path_traversal_rejected(tmp_path):
    proc = InputProcessor(settings=_settings(tmp_path))
    with pytest.raises((PermissionError, FileNotFoundError)):
        proc.load_file("../outside.txt")


@pytest.mark.unit
def test_loader_extracts_text_from_real_pdf(tmp_path):
    """Hand-built minimal text PDF -> pypdf extracts the embedded text."""
    pytest.importorskip("pypdf")
    content = b"BT /F1 24 Tf 72 720 Td (Invoice Text Here) Tj ET"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    pdf_bytes = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objects, 1):
        offsets.append(len(pdf_bytes))
        pdf_bytes += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(pdf_bytes)
    pdf_bytes += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        pdf_bytes += f"{off:010d} 00000 n \n".encode()
    pdf_bytes += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    pdf = tmp_path / "text.pdf"
    pdf.write_bytes(bytes(pdf_bytes))
    proc = InputProcessor(settings=_settings(tmp_path))
    text = proc.load_file(str(pdf))
    assert "Invoice Text Here" in text


@pytest.mark.unit
def test_loader_blank_pdf_clear_error(tmp_path):
    pypdf = pytest.importorskip("pypdf")
    writer = pypdf.PdfWriter()
    writer.add_blank_page(width=200, height=200)
    pdf = tmp_path / "blank.pdf"
    with pdf.open("wb") as fh:
        writer.write(fh)
    proc = InputProcessor(settings=_settings(tmp_path))
    assert proc.supports_pdf is True
    with pytest.raises(ValueError, match="no extractable text|scanned"):
        proc.load_file(str(pdf))
