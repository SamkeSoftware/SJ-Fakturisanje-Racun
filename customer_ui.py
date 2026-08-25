"""Customer management window."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from company import CompanyStore
from customer import Customer, CustomerStore


def launch_customer_gui(parent: tk.Misc | None = None) -> None:
    embedded = parent is not None
    root = ttk.Frame(parent, padding=4) if embedded else (tk.Toplevel() if tk._default_root else tk.Tk())
    if embedded:
        root.pack(fill="both", expand=True)
    else:
        root.title("Customers")
        root.geometry("1050x600")
        root.minsize(850, 480)
    company_store = CompanyStore()
    companies = company_store.list_companies()
    if not companies:
        messagebox.showinfo("Customers", "Create a company before adding customers.", parent=root)
        root.destroy()
        return

    company_names = [f"{company.code} - {company.name}" for company in companies]
    selected_company = tk.StringVar(value=company_names[0])
    customers: list[Customer] = []

    top = ttk.Frame(root, padding=8)
    top.pack(fill="x")
    ttk.Label(top, text="Company").pack(side="left")
    company_box = ttk.Combobox(top, textvariable=selected_company,
                               values=company_names, state="readonly", width=45)
    company_box.pack(side="left", padx=8)

    table = ttk.Treeview(root, columns=("code", "name", "city", "contact", "pib"),
                         show="headings")
    for column, title, width in (("code", "Code", 90), ("name", "Name", 300),
                                 ("city", "City", 180), ("contact", "Contact", 220),
                                 ("pib", "PIB", 120)):
        table.heading(column, text=title)
        table.column(column, width=width, anchor="w")
    table.pack(fill="both", expand=True, padx=10, pady=5)

    def current_company():
        return companies[company_names.index(selected_company.get())]

    def refresh() -> None:
        nonlocal customers
        try:
            customers = CustomerStore(current_company(), company_store).list_customers()
        except ValueError as exc:
            messagebox.showerror("Cannot load customers", str(exc), parent=root)
            customers = []
        table.delete(*table.get_children())
        for item in customers:
            table.insert("", tk.END, values=(item.code, item.name, item.city, item.contact, item.pib))

    def edit_customer(existing: Customer | None = None) -> None:
        dialog = tk.Toplevel(root)
        dialog.title("Customer details")
        dialog.transient(root)
        fields = (("Code", "code"), ("Name", "name"), ("City", "city"),
                  ("Address", "address"), ("Contact", "contact"),
                  ("Bank account", "bank_account"), ("PIB", "pib"), ("JIB", "jib"),
                  ("VAT %", "vat_rate"))
        values = {key: tk.StringVar(value=getattr(existing, key, "")) for _, key in fields}
        for row, (label, key) in enumerate(fields):
            ttk.Label(dialog, text=label).grid(row=row, column=0, sticky="w", padx=8, pady=3)
            ttk.Entry(dialog, textvariable=values[key], width=45).grid(
                row=row, column=1, sticky="ew", padx=8, pady=3
            )

        def save() -> None:
            data = {key: values[key].get().strip() for _, key in fields}
            if not data["code"] or not data["name"]:
                messagebox.showerror("Invalid customer", "Code and name are required.", parent=dialog)
                return
            if any(item.code == data["code"] and item is not existing for item in customers):
                messagebox.showerror("Invalid customer", "Customer code already exists.", parent=dialog)
                return
            item = Customer(**data)
            updated = customers.copy()
            if existing:
                updated[updated.index(existing)] = item
            else:
                updated.append(item)
            try:
                CustomerStore(current_company(), company_store).save_all(updated)
            except OSError as exc:
                messagebox.showerror("Cannot save customer", str(exc), parent=dialog)
                return
            refresh()
            dialog.destroy()

        ttk.Button(dialog, text="Save", command=save).grid(
            row=len(fields), column=1, sticky="e", padx=8, pady=8
        )
        dialog.columnconfigure(1, weight=1)

    def selected_customer() -> Customer | None:
        rows = table.selection()
        return customers[table.index(rows[0])] if rows else None

    def delete_customer() -> None:
        item = selected_customer()
        if not item or not messagebox.askyesno("Delete customer",
                                                f"Delete {item.name}?", parent=root):
            return
        updated = [customer for customer in customers if customer is not item]
        try:
            CustomerStore(current_company(), company_store).save_all(updated)
        except OSError as exc:
            messagebox.showerror("Cannot delete customer", str(exc), parent=root)
            return
        refresh()

    company_box.bind("<<ComboboxSelected>>", lambda _event: refresh())
    buttons = ttk.Frame(root)
    buttons.pack(fill="x", padx=10, pady=(0, 10))
    ttk.Button(buttons, text="Add customer", command=edit_customer).pack(side="left")
    ttk.Button(buttons, text="Edit selected",
               command=lambda: edit_customer(selected_customer())).pack(side="left", padx=6)
    ttk.Button(buttons, text="Delete selected", command=delete_customer).pack(side="left")
    refresh()
    if not embedded and root is not tk._default_root:
        root.transient(tk._default_root)
    if not embedded:
        root.mainloop()
