"""Invoice extraction schema (Task 1).

Design rule (mission §8): the schema validates *structure* strictly
(``extra="forbid"``, types, ranges, date/currency normalization) but it does
NOT reject an invoice whose printed total disagrees with its line items.
Extracted values are preserved verbatim; monetary consistency is checked
separately by ``datheon.utils.json_parser.validate_invoice_consistency``
and surfaced as warnings so an evaluator can see "what the document says"
versus "what the document should say".
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

_DATE_FORMATS = (
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%Y/%m/%d",
    "%d %b %Y",
    "%d %B %Y",
    "%b %d, %Y",
    "%B %d, %Y",
)


def _parse_date(value: Any) -> Any:
    """Normalize common human date formats to ``datetime.date`` (else pass through)."""
    if isinstance(value, date) or value is None:
        return value
    if isinstance(value, str):
        text = value.strip()
        for fmt in _DATE_FORMATS:
            try:
                return datetime.strptime(text, fmt).date()
            except ValueError:
                continue
    return value


def _quantize_money(value: Any) -> Any:
    """Coerce int/float/str/Decimal monetary input to a 2dp Decimal."""
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, (str, int, float)):
        return Decimal(str(value)).quantize(Decimal("0.01"))
    if isinstance(value, Decimal):
        return value.quantize(Decimal("0.01"))
    return value


class LineItem(BaseModel):
    """One invoice line item. ``amount`` is calculated, never extracted."""

    model_config = ConfigDict(extra="forbid")

    description: str = Field(..., min_length=1, description="Line item description")
    quantity: int = Field(default=1, gt=0, description="Quantity of items")
    unit_price: Decimal = Field(..., ge=0, description="Unit price per item")
    discount: Decimal = Field(
        default=Decimal("0"), ge=0, description="Discount amount per line item"
    )

    @field_validator("unit_price", "discount", mode="before")
    @classmethod
    def quantize_line_money(cls, v: Any) -> Any:
        return _quantize_money(v)

    @property
    def amount(self) -> Decimal:
        """Calculated line amount: ``quantity * unit_price - discount``."""
        return (self.unit_price * self.quantity - self.discount).quantize(Decimal("0.01"))


class Invoice(BaseModel):
    """Validated invoice fields extracted from unstructured text."""

    model_config = ConfigDict(extra="forbid")

    # Required identification fields
    invoice_number: str = Field(..., min_length=1, description="Invoice number")
    invoice_date: date = Field(..., description="Invoice issue date")
    due_date: date | None = Field(default=None, description="Payment due date")

    # Supplier information
    supplier_name: str = Field(..., min_length=1, description="Supplier/vendor name")
    supplier_address: str | None = Field(default=None, description="Supplier address")

    # Customer information
    customer_name: str | None = Field(default=None, description="Customer name")
    customer_address: str | None = Field(default=None, description="Customer address")

    # Financial fields (extracted verbatim; consistency checked downstream)
    currency: str = Field(
        default="USD", min_length=3, max_length=3, description="ISO 4217 currency code"
    )
    line_items: list[LineItem] = Field(..., min_length=1, description="Invoice line items")
    subtotal: Decimal = Field(..., ge=0, description="Subtotal before tax and discounts")
    tax: Decimal = Field(default=Decimal("0"), ge=0, description="Tax amount")
    discount: Decimal = Field(default=Decimal("0"), ge=0, description="Total discount amount")
    total: Decimal = Field(..., ge=0, description="Invoice total amount")

    # Payment terms
    payment_terms: str | None = Field(default=None, description="Payment terms description")

    @field_validator("invoice_date", "due_date", mode="before")
    @classmethod
    def normalize_dates(cls, v: Any) -> Any:
        return _parse_date(v)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, v: str) -> str:
        code = v.strip().upper()
        if not (len(code) == 3 and code.isalpha()):
            raise ValueError(f"Currency must be a 3-letter ISO code, got {v!r}")
        return code

    @field_validator("subtotal", "tax", "discount", "total", mode="before")
    @classmethod
    def quantize_decimals(cls, v: Any) -> Any:
        return _quantize_money(v)
