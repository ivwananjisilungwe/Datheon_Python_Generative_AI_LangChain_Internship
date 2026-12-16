"""Invoice extraction schema (Task 1)."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator


class LineItem(BaseModel):
    description: str = Field(..., min_length=1)
    quantity: int = Field(default=1, gt=0)
    unit_price: Decimal = Field(..., ge=0)

    @property
    def amount(self) -> Decimal:
        return (self.unit_price * self.quantity).quantize(Decimal("0.01"))


class Invoice(BaseModel):
    """Validated invoice fields extracted from unstructured text."""

    vendor_name: str = Field(..., min_length=1)
    invoice_number: str = Field(..., min_length=1)
    invoice_date: date
    currency: str = Field(default="USD", min_length=3, max_length=3)
    line_items: list[LineItem] = Field(..., min_length=1)
    subtotal: Decimal = Field(..., ge=0)
    tax: Decimal = Field(default=Decimal("0"), ge=0)
    total: Decimal = Field(..., ge=0)

    @model_validator(mode="after")
    def check_total(self) -> "Invoice":
        expected = self.subtotal + self.tax
        if abs(self.total - expected) > Decimal("0.02"):
            raise ValueError(
                f"Invoice total {self.total} != subtotal + tax {expected} "
                "(tolerance 0.02)"
            )
        return self
