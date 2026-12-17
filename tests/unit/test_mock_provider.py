"""Mock provider determinism + labelling tests."""

import asyncio

import pytest

from datheon.config.settings import Settings
from datheon.providers.base import ProviderError
from datheon.providers.factory import get_provider
from datheon.providers.mock import MockProvider
from datheon.schemas.invoice import Invoice
from datheon.schemas.resume import Resume


def canned_invoice_provider() -> MockProvider:
    p = MockProvider()
    p.register_canned(
        "Invoice",
        {
            "supplier_name": "ACME Ltd",
            "invoice_number": "1042",
            "invoice_date": "2026-01-05",
            "currency": "USD",
            "line_items": [
                {"description": "Widgets", "quantity": 2, "unit_price": "10.00"}
            ],
            "subtotal": "20.00",
            "tax": "0.00",
            "discount": "0.00",
            "total": "20.00",
        },
    )
    return p


@pytest.mark.unit
@pytest.mark.mock
def test_mock_structured_roundtrip():
    p = canned_invoice_provider()
    invoice = asyncio.run(p.complete_structured("extract", Invoice))
    assert isinstance(invoice, Invoice)
    assert invoice.supplier_name == "ACME Ltd"
    assert invoice.total == invoice.subtotal + invoice.tax - invoice.discount


@pytest.mark.unit
@pytest.mark.mock
def test_mock_is_labelled():
    p = MockProvider()
    assert p.is_mock is True
    assert p.get_provider_name() == "mock"


@pytest.mark.unit
@pytest.mark.mock
def test_mock_stream_is_labelled():
    p = MockProvider()

    async def collect() -> str:
        return "".join([chunk async for chunk in p.stream_text("hello")] )

    out = asyncio.run(collect())
    assert "[MOCK RESPONSE" in out


@pytest.mark.unit
def test_factory_mock_and_missing_key_errors():
    s = Settings(_env_file=None)
    assert isinstance(get_provider(mock=True, settings=s), MockProvider)
    with pytest.raises(ProviderError):
        get_provider(provider="gemini", settings=s)  # no key set
    with pytest.raises(ProviderError):
        get_provider(provider="openai", settings=s)
    with pytest.raises(ProviderError):
        get_provider(provider="bogus", settings=s)


@pytest.mark.unit
def test_resume_schema_via_mock():
    p = MockProvider()
    p.register_canned(
        "Resume",
        {
            "full_name": "Test Person",
            "email": "test@example.com",
            "phone": None,
            "technical_skills": ["python"],
            "experience": [],
            "education": [],
        },
    )
    resume = asyncio.run(p.complete_structured("extract", Resume))
    assert resume.email == "test@example.com"

