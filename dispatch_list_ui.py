"""Stored dispatch note register."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from company import CompanyStore
from customer import CustomerStore
from dispatch_note_ui import launch_dispatch_note_gui
from invoice_store import InvoiceStore


def launch_dispatch_list_gui(parent: tk.Misc | None = None) -> None:
    embedded = parent is not None
    root = ttk.Frame(parent, padding=4) if embedded else (tk.Toplevel() if tk._default_root else tk.Tk())
    if embedded:
        root.pack(fill="both", expand=True)
    else:
        root.title("Dispatch notes")
        root.geometry("1000x620")
        root.minsize(800, 480)
    company_store = CompanyStore()
    companies = company_store.list_companies()
    if not companies:
        messagebox.showinfo("Dispatch notes", "Create a company before viewing dispatch notes.",
                            parent=root)
        root.destroy()
        return
    company_names = [f"{item.code} - {item.name}" for item in companies]
    selected_company = tk.StringVar(value=company_names[0])
    all_notes, visible_notes = [], []

    top = ttk.Frame(root, padding=8)
    top.pack(fill="x")
    ttk.Label(top, text="Company").pack(side="left")
    company_box = ttk.Combobox(top, textvariable=selected_company, values=company_names,
                               state="readonly", width=34)
    company_box.pack(side="left", padx=8)
    table = ttk.Treeview(root, columns=("number", "date", "customer", "delivery", "status"),
                         show="headings")
    for column, title, width in (("number", "Number", 110), ("date", "Issue date", 130),
                                 ("customer", "Customer", 300), ("delivery", "Delivery date", 130),
                                 ("status", "Status", 120)):
        table.heading(column, text=title)
        table.column(column, width=width, anchor="w")
    table.pack(fill="both", expand=True, padx=10, pady=5)

    def current_company():
        return companies[company_names.index(selected_company.get())]

    def load() -> None:
        nonlocal all_notes
        try:
            codes = [item.code for item in CustomerStore(
                current_company(), company_store).list_customers()]
            store = InvoiceStore(current_company(), company_store, "dispatch_notes")
            codes.extend(path.name for path in store.folder.iterdir() if path.is_dir())
            all_notes = []
            for code in set(codes):
                all_notes.extend(store.list_for_customer(code))
        except ValueError as exc:
            messagebox.showerror("Cannot load dispatch notes", str(exc), parent=root)
            all_notes = []
        refresh()

    def refresh() -> None:
        nonlocal visible_notes
        visible_notes = sorted(all_notes,
                               key=lambda item: (item.issued_on, item.invoice_number),
                               reverse=True)
        table.delete(*table.get_children())
        for item in visible_notes:
            table.insert("", tk.END, values=(
                item.invoice_number, item.issued_on.isoformat(), item.customer,
                item.due_on.isoformat(), "Delivered" if item.paid else "Pending",
            ))

    def selected():
        rows = table.selection()
        return visible_notes[table.index(rows[0])] if rows else None

    def edit() -> None:
        item = selected()
        if not item:
            return
        for child in root.winfo_children():
            child.destroy()
        launch_dispatch_note_gui(root, existing=item,
                                 on_close=lambda: launch_dispatch_list_gui(root))

    def new() -> None:
        for child in root.winfo_children():
            child.destroy()
        launch_dispatch_note_gui(root, on_close=lambda: launch_dispatch_list_gui(root))

    def toggle_status() -> None:
        item = selected()
        if item:
            InvoiceStore(current_company(), company_store, "dispatch_notes").mark_paid(
                item, not item.paid)
            load()

    def delete() -> None:
        item = selected()
        if item and messagebox.askyesno("Delete dispatch note",
                                        f"Delete note {item.invoice_number}?", parent=root):
            InvoiceStore(current_company(), company_store, "dispatch_notes").delete(item)
            load()

    buttons = ttk.Frame(root, padding=8)
    buttons.pack(fill="x")
    ttk.Button(buttons, text="Refresh", command=load).pack(side="left")
    ttk.Button(buttons, text="Open / edit selected", command=edit).pack(side="left", padx=6)
    ttk.Button(buttons, text="Mark delivered / pending",
               command=toggle_status).pack(side="left")
    ttk.Button(buttons, text="Delete selected", command=delete).pack(side="left", padx=6)
    ttk.Button(buttons, text="New dispatch note", command=new).pack(side="right")
    table.bind("<Double-1>", lambda _event: edit())
    company_box.bind("<<ComboboxSelected>>", lambda _event: load())
    load()
    if not embedded and root is not tk._default_root:
        root.transient(tk._default_root)
    if not embedded:
        root.mainloop()
