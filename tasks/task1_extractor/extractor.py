"""Task 1 extraction logic (foundation smoke version).

Full implementation (file ingestion, live providers) lands in
DATHEON-GENAI-01. This module already exercises the real provider ->
prompt -> Pydantic validation path with the mock provider.
"""

import asyncio
from decimal import Decimal

from datheon.prompts.templates import invoice_prompt, resume_prompt
from datheon.providers.base import AbstractProvider
from datheon.schemas.invoice import Invoice
from datheon.schemas.resume import Resume

SAMPLE_INVOICE_TEXT = (
    "ACME Ltd, Invoice #1042, dated 2026-01-05. Widgets x2 @ 10.00. "
    "Subtotal 20.00, Tax 0.00, Discount 0.00, Total 20.00 USD."
)


def mock_invoice_payload() -> dict:
    return {
        "supplier_name": "ACME Ltd",
        "invoice_number": "1042",
        "invoice_date": "2026-01-05",
        "currency": "USD",
        "line_items": [{"description": "Widgets", "quantity": 2, "unit_price": "10.00"}],
        "subtotal": Decimal("20.00"),
        "tax": Decimal("0.00"),
        "discount": Decimal("0.00"),
        "total": Decimal("20.00"),
    }


async def extract_invoice(text: str, provider: AbstractProvider) -> Invoice:
    return await provider.complete_structured(invoice_prompt(text), Invoice)


async def extract_resume(text: str, provider: AbstractProvider) -> Resume:
    return await provider.complete_structured(resume_prompt(text), Resume)


def extract_invoice_sync(text: str, provider: AbstractProvider) -> Invoice:
    return asyncio.run(extract_invoice(text, provider))
