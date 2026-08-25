"""Reports and analysis screens."""

from __future__ import annotations

import tkinter as tk
from collections import defaultdict
from decimal import Decimal
from tkinter import ttk

from company import CompanyStore
from invoice_store import InvoiceStore


def _invoices():
    result = []
    companies = CompanyStore().list_companies()
    for company in companies:
        store = InvoiceStore(company, folder_name="invoices")
        for folder in store.folder.iterdir():
            if folder.is_dir():
                result.extend(store.list_for_customer(folder.name))
    return result


def launch_reports_gui(parent: tk.Misc) -> None:
    frame = ttk.Frame(parent, padding=18)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text="Reports", font=("Segoe UI", 16, "bold")).pack(anchor="w")
    ttk.Label(frame, text="Invoice totals grouped by currency.").pack(anchor="w", pady=(2, 14))

    invoices = _invoices()
    totals = defaultdict(lambda: {"subtotal": Decimal("0"), "vat": Decimal("0"),
                                  "total": Decimal("0"), "paid": Decimal("0"), "count": 0})
    for invoice in invoices:
        values = totals[invoice.currency]
        values["subtotal"] += invoice.subtotal
        values["vat"] += invoice.vat
        values["total"] += invoice.total
        values["paid"] += invoice.total if invoice.paid else Decimal("0")
        values["count"] += 1

    columns = ("currency", "count", "subtotal", "vat", "total", "paid", "unpaid")
    table = ttk.Treeview(frame, columns=columns, show="headings")
    headings = ("Currency", "Invoices", "Subtotal", "VAT", "Total", "Paid", "Unpaid")
    for column, heading in zip(columns, headings):
        table.heading(column, text=heading)
        table.column(column, width=115, anchor="e" if column not in ("currency",) else "w")
    table.pack(fill="both", expand=True)
    for currency, values in sorted(totals.items()):
        table.insert("", "end", values=(
            currency, values["count"], f"{values['subtotal']:.2f}",
            f"{values['vat']:.2f}", f"{values['total']:.2f}",
            f"{values['paid']:.2f}", f"{values['total'] - values['paid']:.2f}",
        ))
    if not totals:
        ttk.Label(frame, text="No invoices available yet.").pack(anchor="w", pady=12)


def launch_analysis_gui(parent: tk.Misc) -> None:
    frame = ttk.Frame(parent, padding=18)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text="Analysis", font=("Segoe UI", 16, "bold")).pack(anchor="w")
    ttk.Label(frame, text="Customer sales ranking based on saved invoices.").pack(
        anchor="w", pady=(2, 14)
    )

    customers = defaultdict(lambda: {"total": Decimal("0"), "count": 0})
    for invoice in _invoices():
        key = invoice.customer or "Walk-in customer"
        customers[(key, invoice.currency)]["total"] += invoice.total
        customers[(key, invoice.currency)]["count"] += 1

    columns = ("customer", "currency", "invoices", "sales")
    table = ttk.Treeview(frame, columns=columns, show="headings")
    for column, heading, width in (
        ("customer", "Customer", 280), ("currency", "Currency", 100),
        ("invoices", "Invoices", 100), ("sales", "Sales", 150),
    ):
        table.heading(column, text=heading)
        table.column(column, width=width, anchor="e" if column != "customer" else "w")
    table.pack(fill="both", expand=True)
    rows = sorted(customers.items(), key=lambda item: item[1]["total"], reverse=True)
    for (customer, currency), values in rows:
        table.insert("", "end", values=(
            customer, currency, values["count"], f"{values['total']:.2f} {currency}"
        ))
    if not rows:
        ttk.Label(frame, text="No invoices available yet.").pack(anchor="w", pady=12)
