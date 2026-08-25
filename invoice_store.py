"""Persistent invoices scoped to a company and customer."""

from __future__ import annotations

import json
import re
from dataclasses import replace
from datetime import date
from pathlib import Path

from company import Company, CompanyStore
from invoice import Invoice, InvoiceItem, parse_decimal


class InvoiceStore:
    def __init__(self, company: Company, companies: CompanyStore | None = None,
                 folder_name: str = "invoices") -> None:
        company_store = companies or CompanyStore()
        self.folder = (company_store.companies_dir /
                       company_store._folder_name(company) / folder_name)
        self.folder.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _filename(number: str) -> str:
        safe = re.sub(r"[^A-Za-z0-9._-]+", "_", number.strip())
        return safe or "invoice"

    def save(self, invoice: Invoice) -> Path:
        customer_folder = self.folder / (invoice.customer_code or "walk-in")
        customer_folder.mkdir(parents=True, exist_ok=True)
        path = customer_folder / f"{self._filename(invoice.invoice_number)}.json"
        path.write_text(json.dumps(invoice.to_dict(), indent=2), encoding="utf-8")
        return path

    def list_for_customer(self, customer_code: str) -> list[Invoice]:
        folder = self.folder / (customer_code or "walk-in")
        if not folder.is_dir():
            return []
        invoices = []
        for path in sorted(folder.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                items = [InvoiceItem(item["description"], parse_decimal(item["quantity"], "quantity"),
                                     parse_decimal(item["unit_price"], "unit price"))
                         for item in data["items"]]
                invoices.append(Invoice(
                    customer=data["customer"], items=items,
                    vat_rate=parse_decimal(data["vat_rate"], "vat rate"),
                    invoice_number=data.get("invoice_number", ""),
                    issued_on=date.fromisoformat(data["issued_on"]),
                    due_on=date.fromisoformat(data.get("due_on", data["issued_on"])),
                    paid=bool(data.get("paid", False)),
                    customer_code=data.get("customer_code", customer_code),
                    remarks=data.get("remarks", ""),
                    currency=data.get("currency", "BAM"),
                ))
            except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
                raise ValueError(f"cannot read invoice {path.name}: {exc}") from exc
        return invoices

    def mark_paid(self, invoice: Invoice, paid: bool) -> None:
        self.save(replace(invoice, paid=paid))

    def delete(self, invoice: Invoice) -> None:
        path = self.folder / (invoice.customer_code or "walk-in") / f"{self._filename(invoice.invoice_number)}.json"
        if path.is_file():
            path.unlink()
