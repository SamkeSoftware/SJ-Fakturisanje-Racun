"""Invoice data model and formatting helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

CENT = Decimal("0.01")


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def parse_decimal(value: str, field: str) -> Decimal:
    try:
        result = Decimal(value.replace(",", "."))
    except InvalidOperation as exc:
        raise ValueError(f"{field} must be a number: {value!r}") from exc
    if not result.is_finite():
        raise ValueError(f"{field} must be finite: {value!r}")
    return result


@dataclass(frozen=True)
class InvoiceItem:
    description: str
    quantity: Decimal
    unit_price: Decimal

    @property
    def total(self) -> Decimal:
        return money(self.quantity * self.unit_price)


@dataclass
class Invoice:
    customer: str
    items: list[InvoiceItem]
    vat_rate: Decimal = Decimal("0")
    invoice_number: str = ""
    issued_on: date = field(default_factory=date.today)
    due_on: date = field(default_factory=date.today)
    paid: bool = False
    customer_code: str = ""
    remarks: str = ""
    currency: str = "BAM"

    def __post_init__(self) -> None:
        if not self.customer.strip():
            raise ValueError("customer must not be empty")
        if not self.items:
            raise ValueError("at least one item is required")
        if self.vat_rate < 0 or self.vat_rate > 100:
            raise ValueError("vat rate must be between 0 and 100")
        for item in self.items:
            if not item.description.strip():
                raise ValueError("item description must not be empty")
            if item.quantity <= 0:
                raise ValueError("item quantity must be greater than zero")
            if item.unit_price < 0:
                raise ValueError("item price must not be negative")

    @property
    def subtotal(self) -> Decimal:
        return money(sum((item.total for item in self.items), Decimal("0")))

    @property
    def vat(self) -> Decimal:
        return money(self.subtotal * self.vat_rate / Decimal("100"))

    @property
    def total(self) -> Decimal:
        return money(self.subtotal + self.vat)

    def to_dict(self) -> dict[str, object]:
        return {
            "invoice_number": self.invoice_number,
            "issued_on": self.issued_on.isoformat(),
            "due_on": self.due_on.isoformat(),
            "paid": self.paid,
            "customer_code": self.customer_code,
            "remarks": self.remarks,
            "currency": self.currency,
            "customer": self.customer,
            "vat_rate": str(self.vat_rate),
            "items": [
                {"description": item.description, "quantity": str(item.quantity),
                 "unit_price": str(money(item.unit_price)), "total": str(item.total)}
                for item in self.items
            ],
            "subtotal": str(self.subtotal),
            "vat": str(self.vat),
            "total": str(self.total),
        }

    def to_text(self) -> str:
        lines = [
            "INVOICE", "=" * 72,
            f"Number:  {self.invoice_number or '(not assigned)'}",
            f"Date:    {self.issued_on.isoformat()}",
            f"Due:     {self.due_on.isoformat()}",
            f"Customer:{self.customer}", "",
            f"{'Description':<35} {'Qty':>8} {'Unit price':>12} {'Amount':>12}",
            "-" * 72,
        ]
        for item in self.items:
            lines.append(
                f"{item.description[:35]:<35} {item.quantity:>8} "
                f"{money(item.unit_price):>12.2f} {item.total:>12.2f}"
            )
        lines.extend([
            "-" * 72,
            f"{'Subtotal':>59} {self.subtotal:>12.2f} {self.currency}",
            f"{f'VAT ({self.vat_rate:g}%)':>59} {self.vat:>12.2f} {self.currency}",
            f"{'TOTAL':>59} {self.total:>12.2f} {self.currency}",
        ])
        return "\n".join(lines)


def parse_item(value: str) -> InvoiceItem:
    parts = value.rsplit(":", 2)
    if len(parts) != 3:
        raise ValueError(f"invalid item {value!r}; use DESCRIPTION:QUANTITY:UNIT_PRICE")
    description, quantity, unit_price = (part.strip() for part in parts)
    return InvoiceItem(description, parse_decimal(quantity, "quantity"),
                       parse_decimal(unit_price, "unit price"))
