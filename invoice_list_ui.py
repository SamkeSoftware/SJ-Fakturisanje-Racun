"""Invoice register showing stored invoices, filtered by date."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from company import CompanyStore
from customer import CustomerStore
from invoice import Invoice
from invoice_store import InvoiceStore
from invoice_ui import launch_invoice_gui


def launch_invoice_list_gui(parent: tk.Misc | None = None) -> None:
    embedded = parent is not None
    root = ttk.Frame(parent, padding=4) if embedded else (tk.Toplevel() if tk._default_root else tk.Tk())
    if embedded:
        root.pack(fill="both", expand=True)
    else:
        root.title("Invoices")
        root.geometry("1000x620")
        root.minsize(800, 480)
    company_store = CompanyStore()
    companies = company_store.list_companies()
    if not companies:
        messagebox.showinfo("Invoices", "Create a company before viewing invoices.", parent=root)
        root.destroy()
        return

    company_names = [f"{item.code} - {item.name}" for item in companies]
    selected_company = tk.StringVar(value=company_names[0])
    all_invoices: list[Invoice] = []
    visible_invoices: list[Invoice] = []

    top = ttk.Frame(root, padding=8)
    top.pack(fill="x")
    ttk.Label(top, text="Company").pack(side="left")
    company_box = ttk.Combobox(top, textvariable=selected_company, values=company_names,
                               state="readonly", width=34)
    company_box.pack(side="left", padx=8)

    table = ttk.Treeview(root, columns=("number", "date", "customer", "due", "total", "status"),
                         show="headings")
    for column, title, width in (("number", "Number", 100), ("date", "Date", 120),
                                 ("customer", "Customer", 280), ("due", "Due date", 120),
                                 ("total", "Total", 120), ("status", "Status", 110)):
        table.heading(column, text=title)
        table.column(column, width=width, anchor="e" if column == "total" else "w")
    table.pack(fill="both", expand=True, padx=10, pady=5)

    def current_company():
        return companies[company_names.index(selected_company.get())]

    def load_invoices() -> None:
        nonlocal all_invoices
        try:
            customer_codes = [item.code for item in CustomerStore(
                current_company(), company_store).list_customers()]
            customer_codes.append("walk-in")
            store = InvoiceStore(current_company(), company_store)
            customer_codes.extend(
                path.name for path in store.folder.iterdir() if path.is_dir()
            )
            all_invoices = []
            for code in set(customer_codes):
                all_invoices.extend(store.list_for_customer(code))
        except ValueError as exc:
            messagebox.showerror("Cannot load invoices", str(exc), parent=root)
            all_invoices = []
        refresh_table()

    def refresh_table() -> None:
        nonlocal visible_invoices
        visible_invoices = sorted(
            all_invoices, key=lambda item: (item.issued_on, item.invoice_number), reverse=True
        )
        table.delete(*table.get_children())
        for item in visible_invoices:
            table.insert("", tk.END, values=(
                item.invoice_number, item.issued_on.isoformat(), item.customer,
                item.due_on.isoformat(), f"{item.total:.2f}",
                "Paid" if item.paid else "Unpaid",
            ))

    def selected_invoice() -> Invoice | None:
        rows = table.selection()
        return visible_invoices[table.index(rows[0])] if rows else None

    def open_invoice() -> None:
        item = selected_invoice()
        if item:
            for child in root.winfo_children():
                child.destroy()
            launch_invoice_gui(root, existing=item,
                               on_close=lambda: launch_invoice_list_gui(root))

    def toggle_paid() -> None:
        item = selected_invoice()
        if item:
            InvoiceStore(current_company(), company_store).mark_paid(item, not item.paid)
            load_invoices()

    def edit_invoice() -> None:
        item = selected_invoice()
        if not item:
            return
        for child in root.winfo_children():
            child.destroy()
        launch_invoice_gui(
            root,
            existing=item,
            on_close=lambda: launch_invoice_list_gui(root),
        )

    def delete_invoice() -> None:
        item = selected_invoice()
        if not item or not messagebox.askyesno(
            "Delete invoice", f"Delete invoice {item.invoice_number}?", parent=root
        ):
            return
        try:
            InvoiceStore(current_company(), company_store).delete(item)
        except OSError as exc:
            messagebox.showerror("Cannot delete invoice", str(exc), parent=root)
            return
        load_invoices()

    def new_invoice() -> None:
        for child in root.winfo_children():
            child.destroy()
        launch_invoice_gui(root, on_close=lambda: launch_invoice_list_gui(root))

    buttons = ttk.Frame(root, padding=8)
    buttons.pack(fill="x")
    ttk.Button(buttons, text="Refresh", command=load_invoices).pack(side="left", padx=6)
    ttk.Button(buttons, text="Open selected", command=open_invoice).pack(side="left")
    ttk.Button(buttons, text="Edit selected", command=edit_invoice).pack(side="left", padx=6)
    ttk.Button(buttons, text="Delete selected", command=delete_invoice).pack(side="left")
    ttk.Button(buttons, text="Mark paid / unpaid", command=toggle_paid).pack(side="left", padx=6)
    ttk.Button(buttons, text="New invoice", command=new_invoice).pack(side="right")
    table.bind("<Double-1>", lambda _event: open_invoice())
    company_box.bind("<<ComboboxSelected>>", lambda _event: load_invoices())
    load_invoices()
    if not embedded and root is not tk._default_root:
        root.transient(tk._default_root)
    if not embedded:
        root.mainloop()
