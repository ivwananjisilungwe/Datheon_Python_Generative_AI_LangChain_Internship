"""Integration smoke tests: factory -> mock provider -> Task 1 extractor."""

import pytest
from fastapi.testclient import TestClient

from datheon.providers.factory import get_provider
from datheon.providers.mock import MockProvider
from fastapi_app.main import app
from tasks.task1_extractor.extractor import (
    SAMPLE_INVOICE_TEXT,
    extract_invoice_sync,
    mock_invoice_payload,
)


@pytest.mark.integration
@pytest.mark.mock
def test_task1_extractor_mock_end_to_end():
    provider = get_provider(mock=True)
    assert isinstance(provider, MockProvider)
    provider.register_canned("Invoice", mock_invoice_payload())
    invoice = extract_invoice_sync(SAMPLE_INVOICE_TEXT, provider)
    assert invoice.supplier_name == "ACME Ltd"
    assert invoice.invoice_number == "1042"
    assert len(provider.calls) == 1


@pytest.mark.integration
def test_fastapi_health_endpoint():
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
