"""Pydantic schema validation tests (Task 1 strictness rules)."""

from decimal import Decimal

import pytest
from pydantic import ValidationError

from datheon.schemas.invoice import Invoice
from datheon.schemas.resume import Resume
from datheon.utils.json_parser import validate_invoice_consistency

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
def test_invoice_extracted_total_preserved_consistency_flagged():
    """Mission §8: schema must not rewrite/reject a printed (wrong) total.

    The extracted value is preserved verbatim; the consistency checker
    flags the mismatch as a warning for the caller/evaluator.
    """
    bad = dict(VALID_INVOICE, total="99.99")
    inv = Invoice.model_validate(bad)
    assert inv.total == Decimal("99.99")  # preserved as printed
    warnings = validate_invoice_consistency(inv)
    assert any("Total 99.99" in w for w in warnings)


@pytest.mark.unit
def test_invoice_unexpected_property_rejected():
    bad = dict(VALID_INVOICE, surprise_field="boom")
    with pytest.raises(ValidationError):
        Invoice.model_validate(bad)


@pytest.mark.unit
def test_invoice_currency_and_date_normalization():
    inv = Invoice.model_validate(
        dict(VALID_INVOICE, currency="zmw", invoice_date="05/01/2026", due_date="4 February 2026")
    )
    assert inv.currency == "ZMW"
    assert inv.invoice_date.isoformat() == "2026-01-05"
    assert inv.due_date is not None and inv.due_date.isoformat() == "2026-02-04"


@pytest.mark.unit
def test_invoice_negative_quantity_rejected():
    bad = dict(
        VALID_INVOICE,
        line_items=[{"description": "Widgets", "quantity": 0, "unit_price": "10.00"}],
    )
    with pytest.raises(ValidationError):
        Invoice.model_validate(bad)


@pytest.mark.unit
def test_valid_resume():
    r = Resume.model_validate(
        {"full_name": "A B", "email": "a@b.co", "technical_skills": ["python"]}
    )
    assert r.full_name == "A B"


@pytest.mark.unit
def test_resume_missing_email_is_none_not_fabricated():
    r = Resume.model_validate({"full_name": "A B"})
    assert r.email is None
    assert r.phone is None


@pytest.mark.unit
def test_resume_unexpected_property_rejected():
    with pytest.raises(ValidationError):
        Resume.model_validate({"full_name": "A B", "skills": ["python"]})


@pytest.mark.unit
def test_resume_bad_email_rejected():
    with pytest.raises(ValidationError):
        Resume.model_validate({"full_name": "A B", "email": "not-an-email"})
