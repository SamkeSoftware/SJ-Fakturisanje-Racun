"""Invoice creation and customer invoice history."""

from __future__ import annotations

import json
import os
import tempfile
import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Callable

from company import CompanyStore
from customer import Customer, CustomerStore
from invoice import Invoice, InvoiceItem, parse_decimal
from invoice_store import InvoiceStore
from pdf import write_invoice_pdf
from product import Product, ProductStore


def launch_invoice_gui(parent: tk.Misc | None = None,
                       on_close: Callable[[], None] | None = None,
                       existing: Invoice | None = None,
                       document_type: str = "Invoice",
                       store_kind: str = "invoices") -> None:
    embedded = parent is not None
    root = ttk.Frame(parent, padding=4) if embedded else (tk.Toplevel() if tk._default_root else tk.Tk())
    if embedded:
        root.pack(fill="both", expand=True)
    else:
        root.title(f"{document_type}s")
        root.geometry("1100x760")
        root.minsize(900, 620)
    title_bar = tk.Frame(root, bg="#35c4ed", height=42)
    title_bar.pack(fill="x")
    title_bar.pack_propagate(False)
    tk.Label(title_bar, text=document_type, bg="#35c4ed", fg="white",
             font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=14, pady=8)
    company_store = CompanyStore()
    companies = company_store.list_companies()
    if not companies:
        messagebox.showinfo("Invoices", "Create a company before creating invoices.", parent=root)
        root.destroy()
        return

    company_names = [f"{item.code} - {item.name}" for item in companies]
    selected_company = tk.StringVar(value=company_names[0])
    selected_customer = tk.StringVar()
    customer_names: list[str] = []
    customers: list[Customer] = []
    products: list[Product] = []
    history: list[Invoice] = []
    items: list[InvoiceItem] = list(existing.items) if existing else []
    customer = tk.StringVar(value=existing.customer if existing else "Walk-in customer")
    invoice_number = tk.StringVar(value=existing.invoice_number if existing else "")
    number_mode = tk.StringVar(value="manual" if existing else "automatic")
    vat_rate = tk.StringVar(value=str(existing.vat_rate) if existing else "0")
    currency = tk.StringVar(value=existing.currency if existing else companies[0].currency)
    issue_date = tk.StringVar(value=(existing.issued_on if existing else date.today()).isoformat())
    due_date = tk.StringVar(value=(existing.due_on if existing else date.today()).isoformat())
    product_name, quantity, unit_price = tk.StringVar(), tk.StringVar(value="1"), tk.StringVar()
    receipt_consumed = False

    def current_company():
        return companies[company_names.index(selected_company.get())]

    def invoice_store() -> InvoiceStore:
        return InvoiceStore(current_company(), company_store, store_kind)

    def customer_key() -> str:
        if selected_customer.get() not in customer_names:
            return "walk-in"
        return customers[customer_names.index(selected_customer.get())].code

    def sequence_file() -> Path:
        return invoice_store().folder / "sequences.json"

    def next_receipt() -> int:
        path = sequence_file()
        data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        return int(data.get(customer_key(), 0)) + 1

    def consume_receipt() -> None:
        path = sequence_file()
        data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        data[customer_key()] = next_receipt()
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def update_customer_fields() -> None:
        nonlocal receipt_consumed
        receipt_consumed = False
        if selected_customer.get() not in customer_names:
            customer.set("Walk-in customer")
            return
        item = customers[customer_names.index(selected_customer.get())]
        customer.set(item.name)
        vat_rate.set(item.vat_rate)
        if number_mode.get() == "automatic":
            invoice_number.set(f"{next_receipt():02d}")
        refresh_history()

    def refresh_data() -> None:
        nonlocal customers, products, customer_names
        try:
            customers = CustomerStore(current_company(), company_store).list_customers()
            products = ProductStore(current_company(), "products", company_store).list()
            products += ProductStore(current_company(), "services", company_store).list()
        except ValueError as exc:
            messagebox.showerror("Cannot load company data", str(exc), parent=root)
            customers, products = [], []
        customer_names = [f"{item.code} - {item.name}" for item in customers]
        customer_box["values"] = customer_names
        selected_customer.set(
            next((name for name in customer_names
                  if name.startswith(f"{existing.customer_code} - ")), "")
            if existing else (customer_names[0] if customer_names else "")
        )
        product_box["values"] = [item.name for item in products]
        currency.set(current_company().currency)
        update_customer_fields()
        refresh_history()

    def refresh_history() -> None:
        nonlocal history
        try:
            history = invoice_store().list_for_customer(customer_key())
        except ValueError as exc:
            messagebox.showerror("Cannot load invoices", str(exc), parent=root)
            history = []
        history_table.delete(*history_table.get_children())
        for item in history:
            history_table.insert("", tk.END, values=(
                item.invoice_number, item.issued_on.isoformat(), item.due_on.isoformat(),
                f"{item.total:.2f} {currency.get()}", "Paid" if item.paid else "Unpaid",
            ))

    details = ttk.LabelFrame(root, text="Invoice header", padding=8)
    details.pack(fill="x", padx=10, pady=(10, 5))
    ttk.Label(details, text="Company").grid(row=0, column=0, sticky="w")
    company_box = ttk.Combobox(details, textvariable=selected_company, values=company_names,
                               state="readonly", width=30)
    company_box.grid(row=0, column=1, padx=6, sticky="ew")
    ttk.Label(details, text="Customer").grid(row=0, column=2, sticky="w")
    customer_box = ttk.Combobox(details, textvariable=selected_customer, state="readonly", width=30)
    customer_box.grid(row=0, column=3, padx=6, sticky="ew")
    ttk.Label(details, text="VAT %").grid(row=0, column=4, sticky="w")
    ttk.Entry(details, textvariable=vat_rate, width=8).grid(row=0, column=5, padx=6)
    ttk.Label(details, text="Currency").grid(row=1, column=4, sticky="w")
    ttk.Entry(details, textvariable=currency, width=8, state="readonly").grid(
        row=1, column=5, padx=6
    )
    ttk.Label(details, text="Issue date").grid(row=2, column=0, sticky="w")
    ttk.Entry(details, textvariable=issue_date, width=14).grid(row=2, column=1, sticky="w", padx=6)
    ttk.Label(details, text="Due date").grid(row=2, column=2, sticky="w")
    ttk.Entry(details, textvariable=due_date, width=14).grid(row=2, column=3, sticky="w", padx=6)
    ttk.Label(details, text="Number").grid(row=3, column=0, sticky="w")
    ttk.Radiobutton(details, text="Automatic", variable=number_mode, value="automatic",
                    command=update_customer_fields).grid(row=3, column=1, sticky="w")
    ttk.Radiobutton(details, text="Manual", variable=number_mode, value="manual",
                    command=lambda: invoice_number.set("")).grid(row=3, column=2, sticky="w")
    ttk.Entry(details, textvariable=invoice_number, width=12).grid(row=3, column=3, sticky="w")
    details.columnconfigure(1, weight=1)
    details.columnconfigure(3, weight=1)

    entry_frame = ttk.LabelFrame(root, text="Items", padding=8)
    entry_frame.pack(fill="x", padx=10, pady=5)
    ttk.Label(entry_frame, text="Product / service").grid(row=0, column=0, sticky="w")
    product_box = ttk.Combobox(entry_frame, textvariable=product_name, state="readonly", width=42)
    product_box.grid(row=0, column=1, padx=6, sticky="ew")
    ttk.Label(entry_frame, text="Quantity").grid(row=0, column=2, sticky="w")
    ttk.Entry(entry_frame, textvariable=quantity, width=10).grid(row=0, column=3, padx=6)
    ttk.Label(entry_frame, text="Unit price").grid(row=0, column=4, sticky="w")
    ttk.Entry(entry_frame, textvariable=unit_price, width=12).grid(row=0, column=5, padx=6)
    entry_frame.columnconfigure(1, weight=1)

    def select_product(_event=None) -> None:
        for item in products:
            if item.name == product_name.get():
                unit_price.set(item.price)
                break

    product_box.bind("<<ComboboxSelected>>", select_product)
    table = ttk.Treeview(root, columns=("description", "quantity", "price", "total"),
                         show="headings", height=6)
    for column, title, width in (("description", "Description", 420),
                                 ("quantity", "Quantity", 110), ("price", "Unit price", 130),
                                 ("total", "Amount", 130)):
        table.heading(column, text=title)
        table.column(column, width=width, anchor="e" if column != "description" else "w")
    table.pack(fill="x", padx=10, pady=5)
    def resize_items(_event=None) -> None:
        width = table.winfo_width()
        if width > 0:
            table.column("description", width=max(260, int(width * 0.53)))
            table.column("quantity", width=max(80, int(width * 0.13)))
            table.column("price", width=max(100, int(width * 0.16)))
            table.column("total", width=max(100, int(width * 0.16)))
    table.bind("<Configure>", resize_items)
    for item in items:
        table.insert("", tk.END, values=(item.description, item.quantity,
                                         f"{item.unit_price:.2f} {currency.get()}",
                                         f"{item.total:.2f} {currency.get()}"))

    remarks_frame = ttk.LabelFrame(root, text="Remarks / comments", padding=6)
    remarks_frame.pack(fill="x", padx=10, pady=5)
    remarks_entry = tk.Text(remarks_frame, height=3, wrap="word")
    remarks_entry.pack(fill="x", expand=True)
    if existing:
        remarks_entry.insert("1.0", existing.remarks)

    def make_invoice() -> Invoice:
        if number_mode.get() == "automatic" and not invoice_number.get():
            update_customer_fields()
        return Invoice(customer=customer.get(), items=items.copy(),
                       vat_rate=parse_decimal(vat_rate.get(), "vat rate"),
                       invoice_number=invoice_number.get().strip(),
                       issued_on=date.fromisoformat(issue_date.get()),
                       due_on=date.fromisoformat(due_date.get()),
                       customer_code=customer_key(),
                       remarks=remarks_entry.get("1.0", tk.END).strip(),
                       currency=currency.get().strip() or "BAM")

    def refresh_preview() -> None:
        try:
            invoice = make_invoice()
            preview.configure(state="normal")
            preview.delete("1.0", tk.END)
            preview.insert("1.0", invoice.to_text())
            preview.configure(state="disabled")
        except (ValueError, TypeError) as exc:
            messagebox.showerror("Invalid invoice", str(exc), parent=root)

    def add_item() -> None:
        try:
            if not product_name.get():
                raise ValueError("select a product or service")
            item = InvoiceItem(product_name.get(), parse_decimal(quantity.get(), "quantity"),
                               parse_decimal(unit_price.get(), "unit price"))
            if item.quantity <= 0 or item.unit_price < 0:
                raise ValueError("quantity must be positive and price cannot be negative")
            items.append(item)
            table.insert("", tk.END, values=(item.description, item.quantity,
                                             f"{item.unit_price:.2f} {currency.get()}",
                                             f"{item.total:.2f} {currency.get()}"))
            product_name.set("")
            quantity.set("1")
            unit_price.set("")
            refresh_preview()
        except ValueError as exc:
            messagebox.showerror("Invalid item", str(exc), parent=root)

    def remove_item() -> None:
        rows = table.selection()
        for index in sorted((table.index(row) for row in rows), reverse=True):
            del items[index]
        for row in rows:
            table.delete(row)
        if items:
            refresh_preview()

    def save_invoice(close_after: bool = False) -> None:
        nonlocal receipt_consumed
        try:
            invoice = make_invoice()
            if existing and (
                existing.invoice_number != invoice.invoice_number
                or existing.customer_code != invoice.customer_code
            ):
                invoice_store().delete(existing)
            invoice_store().save(invoice)
            if number_mode.get() == "automatic" and not receipt_consumed:
                consume_receipt()
                receipt_consumed = True
            refresh_history()
            messagebox.showinfo("Saved", "Invoice saved in the company database.", parent=root)
            if close_after:
                root.destroy()
                if on_close:
                    on_close()
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            messagebox.showerror("Cannot save invoice", str(exc), parent=root)

    def save_pdf() -> None:
        nonlocal receipt_consumed
        try:
            invoice = make_invoice()
            path = filedialog.asksaveasfilename(
                parent=root, defaultextension=".pdf",
                filetypes=[("PDF files", "*.pdf")],
            )
            if not path:
                return
            write_invoice_pdf(invoice, Path(path), current_company(),
                              customers[customer_names.index(selected_customer.get())]
                              if selected_customer.get() in customer_names else None)
            invoice_store().save(invoice)
            if number_mode.get() == "automatic" and not receipt_consumed:
                consume_receipt()
                receipt_consumed = True
            refresh_history()
            messagebox.showinfo("Saved", f"PDF invoice saved to:\n{path}", parent=root)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            messagebox.showerror("Cannot create PDF", str(exc), parent=root)

    def print_invoice() -> None:
        nonlocal receipt_consumed
        try:
            invoice = make_invoice()
            with tempfile.NamedTemporaryFile(prefix="sj_invoice_", suffix=".pdf",
                                             delete=False) as temporary:
                path = Path(temporary.name)
            write_invoice_pdf(invoice, path, current_company(),
                              customers[customer_names.index(selected_customer.get())]
                              if selected_customer.get() in customer_names else None)
            invoice_store().save(invoice)
            if number_mode.get() == "automatic" and not receipt_consumed:
                consume_receipt()
                receipt_consumed = True
            os.startfile(path, "open")
        except (OSError, ValueError) as exc:
            messagebox.showerror("Cannot print invoice", str(exc), parent=root)

    def selected_history_invoice() -> Invoice | None:
        rows = history_table.selection()
        return history[history_table.index(rows[0])] if rows else None

    def open_invoice() -> None:
        invoice = selected_history_invoice()
        if invoice:
            messagebox.showinfo("Invoice details", invoice.to_text(), parent=root)

    def toggle_paid() -> None:
        invoice = selected_history_invoice()
        if invoice:
            invoice_store().mark_paid(invoice, not invoice.paid)
            refresh_history()

    history_frame = ttk.LabelFrame(root, text="Customer invoice history", padding=6)
    history_frame.pack(fill="both", expand=True, padx=10, pady=5)
    history_table = ttk.Treeview(history_frame, columns=("number", "issued", "due", "total", "status"),
                                 show="headings", height=6)
    for column, title, width in (("number", "Number", 100), ("issued", "Issue date", 130),
                                 ("due", "Due date", 130), ("total", "Total", 120),
                                 ("status", "Status", 120)):
        history_table.heading(column, text=title)
        history_table.column(column, width=width, anchor="w")
    history_table.pack(fill="both", expand=True)
    def resize_history(_event=None) -> None:
        width = history_table.winfo_width()
        if width > 0:
            history_table.column("number", width=max(80, int(width * 0.12)))
            history_table.column("issued", width=max(100, int(width * 0.14)))
            history_table.column("due", width=max(100, int(width * 0.14)))
            history_table.column("total", width=max(100, int(width * 0.14)))
            history_table.column("status", width=max(90, int(width * 0.12)))
    history_table.bind("<Configure>", resize_history)
    ttk.Button(history_frame, text="Open selected", command=open_invoice).pack(side="left", pady=5)
    ttk.Button(history_frame, text="Mark paid / unpaid", command=toggle_paid).pack(
        side="left", padx=6, pady=5)

    buttons = ttk.Frame(root)
    buttons.pack(fill="x", padx=10, pady=5)
    ttk.Button(buttons, text="Add item", command=add_item).pack(side="left")
    ttk.Button(buttons, text="Remove selected", command=remove_item).pack(side="left", padx=5)
    ttk.Button(buttons, text="Refresh preview", command=refresh_preview).pack(side="left")
    ttk.Button(buttons, text=f"Save {document_type.lower()}", command=save_invoice).pack(side="right")
    ttk.Button(buttons, text="Save PDF", command=save_pdf).pack(side="right", padx=5)
    ttk.Button(buttons, text="Print", command=print_invoice).pack(side="right", padx=5)
    ttk.Button(buttons, text="Save and close",
               command=lambda: save_invoice(True)).pack(side="right", padx=5)
    preview = tk.Text(root, height=12, state="disabled", wrap="none")
    preview.pack(fill="both", expand=True, padx=10, pady=(5, 10))
    company_box.bind("<<ComboboxSelected>>", lambda _event: refresh_data())
    customer_box.bind("<<ComboboxSelected>>", lambda _event: update_customer_fields())
    refresh_data()
    if existing:
        receipt_consumed = True
        refresh_preview()
    if not embedded and root is not tk._default_root:
        root.transient(tk._default_root)
    if not embedded:
        root.mainloop()
