"""Invoice extraction schema (Task 1)."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator, model_validator


class LineItem(BaseModel):
    description: str = Field(..., min_length=1, description="Line item description")
    quantity: int = Field(default=1, gt=0, description="Quantity of items")
    unit_price: Decimal = Field(..., ge=0, description="Unit price per item")
    discount: Decimal = Field(default=Decimal("0"), ge=0, description="Discount amount per line item")

    @property
    def amount(self) -> Decimal:
        return (self.unit_price * self.quantity - self.discount).quantize(Decimal("0.01"))


class Invoice(BaseModel):
    """Validated invoice fields extracted from unstructured text."""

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

    # Financial fields
    currency: str = Field(default="USD", min_length=3, max_length=3, description="ISO 4217 currency code")
    line_items: list[LineItem] = Field(..., min_length=1, description="Invoice line items")
    subtotal: Decimal = Field(..., ge=0, description="Subtotal before tax and discounts")
    tax: Decimal = Field(default=Decimal("0"), ge=0, description="Tax amount")
    discount: Decimal = Field(default=Decimal("0"), ge=0, description="Total discount amount")
    total: Decimal = Field(..., ge=0, description="Invoice total amount")

    # Payment terms
    payment_terms: str | None = Field(default=None, description="Payment terms description")

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, v: str) -> str:
        return v.upper()

    @field_validator("subtotal", "tax", "discount", "total", mode="before")
    @classmethod
    def quantize_decimals(cls, v):
        if isinstance(v, (str, int, float)):
            return Decimal(str(v)).quantize(Decimal("0.01"))
        if isinstance(v, Decimal):
            return v.quantize(Decimal("0.01"))
        return v

    @model_validator(mode="after")
    def check_totals(self) -> "Invoice":
        # Calculate expected total from line items
        line_total = sum(item.amount for item in self.line_items)

        # Verify subtotal matches line items (within tolerance for rounding)
        if abs(self.subtotal - line_total) > Decimal("0.02"):
            raise ValueError(
                f"Subtotal {self.subtotal} != sum of line items {line_total} "
                "(tolerance 0.02)"
            )

        # Verify total = subtotal + tax - discount
        expected_total = self.subtotal + self.tax - self.discount
        if abs(self.total - expected_total) > Decimal("0.02"):
            raise ValueError(
                f"Invoice total {self.total} != subtotal + tax - discount {expected_total} "
                "(tolerance 0.02)"
            )

        # Ensure non-negative quantities
        for item in self.line_items:
            if item.quantity <= 0:
                raise ValueError(f"Line item quantity must be positive: {item.quantity}")
            if item.unit_price < 0:
                raise ValueError(f"Unit price cannot be negative: {item.unit_price}")
            if item.discount < 0:
                raise ValueError(f"Discount cannot be negative: {item.discount}")

        return self
