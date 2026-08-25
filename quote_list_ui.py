"""Stored quote register."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from company import CompanyStore
from customer import CustomerStore
from invoice_store import InvoiceStore
from quote_ui import launch_quote_gui


def launch_quote_list_gui(parent: tk.Misc | None = None) -> None:
    embedded = parent is not None
    root = ttk.Frame(parent, padding=4) if embedded else (tk.Toplevel() if tk._default_root else tk.Tk())
    if embedded:
        root.pack(fill="both", expand=True)
    else:
        root.title("Quotes")
        root.geometry("1000x620")
        root.minsize(800, 480)
    company_store = CompanyStore()
    companies = company_store.list_companies()
    if not companies:
        messagebox.showinfo("Quotes", "Create a company before viewing quotes.", parent=root)
        root.destroy()
        return
    company_names = [f"{item.code} - {item.name}" for item in companies]
    selected_company = tk.StringVar(value=company_names[0])
    all_quotes, visible_quotes = [], []

    top = ttk.Frame(root, padding=8)
    top.pack(fill="x")
    ttk.Label(top, text="Company").pack(side="left")
    company_box = ttk.Combobox(top, textvariable=selected_company, values=company_names,
                               state="readonly", width=34)
    company_box.pack(side="left", padx=8)
    table = ttk.Treeview(root, columns=("number", "date", "customer", "due", "total"),
                         show="headings")
    for column, title, width in (("number", "Number", 110), ("date", "Date", 130),
                                 ("customer", "Customer", 300), ("due", "Valid until", 130),
                                 ("total", "Total", 130)):
        table.heading(column, text=title)
        table.column(column, width=width, anchor="e" if column == "total" else "w")
    table.pack(fill="both", expand=True, padx=10, pady=5)

    def current_company():
        return companies[company_names.index(selected_company.get())]

    def load() -> None:
        nonlocal all_quotes
        try:
            codes = [item.code for item in CustomerStore(
                current_company(), company_store).list_customers()]
            store = InvoiceStore(current_company(), company_store, "quotes")
            codes.extend(path.name for path in store.folder.iterdir() if path.is_dir())
            all_quotes = []
            for code in set(codes):
                all_quotes.extend(store.list_for_customer(code))
        except ValueError as exc:
            messagebox.showerror("Cannot load quotes", str(exc), parent=root)
            all_quotes = []
        refresh()

    def refresh() -> None:
        nonlocal visible_quotes
        visible_quotes = sorted(all_quotes, key=lambda item: (item.issued_on, item.invoice_number),
                                reverse=True)
        table.delete(*table.get_children())
        for item in visible_quotes:
            table.insert("", tk.END, values=(item.invoice_number, item.issued_on.isoformat(),
                                             item.customer, item.due_on.isoformat(),
                                             f"{item.total:.2f}"))

    def selected():
        rows = table.selection()
        return visible_quotes[table.index(rows[0])] if rows else None

    def edit() -> None:
        item = selected()
        if not item:
            return
        for child in root.winfo_children():
            child.destroy()
        launch_quote_gui(root, existing=item,
                         on_close=lambda: launch_quote_list_gui(root))

    def new() -> None:
        for child in root.winfo_children():
            child.destroy()
        launch_quote_gui(root, on_close=lambda: launch_quote_list_gui(root))

    def delete() -> None:
        item = selected()
        if item and messagebox.askyesno("Delete quote", f"Delete quote {item.invoice_number}?",
                                        parent=root):
            InvoiceStore(current_company(), company_store, "quotes").delete(item)
            load()

    buttons = ttk.Frame(root, padding=8)
    buttons.pack(fill="x")
    ttk.Button(buttons, text="Refresh", command=load).pack(side="left")
    ttk.Button(buttons, text="Open / edit selected", command=edit).pack(side="left", padx=6)
    ttk.Button(buttons, text="Delete selected", command=delete).pack(side="left")
    ttk.Button(buttons, text="New quote", command=new).pack(side="right")
    table.bind("<Double-1>", lambda _event: edit())
    company_box.bind("<<ComboboxSelected>>", lambda _event: load())
    load()
    if not embedded and root is not tk._default_root:
        root.transient(tk._default_root)
    if not embedded:
        root.mainloop()
