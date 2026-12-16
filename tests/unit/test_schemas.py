"""Pydantic schema validation tests."""

import pytest
from pydantic import ValidationError

from datheon.schemas.invoice import Invoice
from datheon.schemas.resume import Resume

VALID_INVOICE = {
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


@pytest.mark.unit
def test_valid_invoice():
    inv = Invoice.model_validate(VALID_INVOICE)
    assert inv.line_items[0].amount == inv.subtotal


@pytest.mark.unit
def test_invoice_total_mismatch_rejected():
    bad = dict(VALID_INVOICE, total="99.99")
    with pytest.raises(ValidationError):
        Invoice.model_validate(bad)


@pytest.mark.unit
def test_valid_resume():
    r = Resume.model_validate(
        {"full_name": "A B", "email": "a@b.co", "skills": ["python"]}
    )
    assert r.full_name == "A B"


@pytest.mark.unit
def test_resume_bad_email_rejected():
    with pytest.raises(ValidationError):
        Resume.model_validate({"full_name": "A B", "email": "not-an-email"})

