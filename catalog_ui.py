"""Company-specific product and service catalog window."""

from __future__ import annotations

import tkinter as tk
from decimal import Decimal
from tkinter import messagebox, ttk

from company import CompanyStore
from product import Product, ProductStore


def launch_catalog_gui(kind: str, parent: tk.Misc | None = None) -> None:
    embedded = parent is not None
    root = ttk.Frame(parent, padding=4) if embedded else (tk.Toplevel() if tk._default_root else tk.Tk())
    if embedded:
        root.pack(fill="both", expand=True)
    else:
        root.title(f"{kind} catalog")
        root.geometry("900x560")
        root.minsize(700, 450)
    company_store = CompanyStore()
    companies = company_store.list_companies()
    if not companies:
        messagebox.showinfo("Catalog", "Create a company before adding catalog entries.", parent=root)
        root.destroy()
        return

    names = [f"{company.code} - {company.name}" for company in companies]
    selected_company = tk.StringVar(value=names[0])
    code, name = tk.StringVar(), tk.StringVar()
    unit = tk.StringVar(value="pcs" if kind == "Goods" else "hour")
    price = tk.StringVar()
    products: list[Product] = []

    top = ttk.Frame(root, padding=8)
    top.pack(fill="x")
    ttk.Label(top, text="Company").pack(side="left")
    company_box = ttk.Combobox(top, textvariable=selected_company, values=names,
                               state="readonly", width=45)
    company_box.pack(side="left", padx=8)

    form = ttk.LabelFrame(root, text=f"Add {kind[:-1].lower()}", padding=8)
    form.pack(fill="x", padx=10, pady=5)
    for column, label, variable, width in (
        (0, "Code", code, 14), (2, "Name", name, 30),
        (4, "Unit", unit, 10), (6, "Price", price, 12),
    ):
        ttk.Label(form, text=label).grid(row=0, column=column, sticky="w")
        ttk.Entry(form, textvariable=variable, width=width).grid(row=0, column=column + 1,
                                                                  padx=5, sticky="ew")
    form.columnconfigure(3, weight=1)

    table = ttk.Treeview(root, columns=("code", "name", "unit", "price"), show="headings")
    for column, title, width in (("code", "Code", 110), ("name", "Name", 400),
                                 ("unit", "Unit", 100), ("price", "Price", 140)):
        table.heading(column, text=title)
        table.column(column, width=width, anchor="e" if column == "price" else "w")
    table.pack(fill="both", expand=True, padx=10, pady=5)

    def company() -> object:
        return companies[names.index(selected_company.get())]

    def refresh() -> None:
        nonlocal products
        try:
            products = ProductStore(company(), "products" if kind == "Goods" else "services",
                                    company_store).list()
        except ValueError as exc:
            messagebox.showerror("Cannot load catalog", str(exc), parent=root)
            products = []
        table.delete(*table.get_children())
        for item in products:
            table.insert("", tk.END, values=(item.code, item.name, item.unit, item.price))

    def add_entry() -> None:
        try:
            item_name = name.get().strip()
            amount = Decimal(price.get().replace(",", "."))
            if not item_name or amount < 0:
                raise ValueError("name is required and price cannot be negative")
            item = Product(code.get().strip(), item_name, unit.get().strip() or "unit", str(amount))
            products.append(item)
            ProductStore(company(), "products" if kind == "Goods" else "services",
                         company_store).save_all(products)
            code.set("")
            name.set("")
            price.set("")
            refresh()
        except (ValueError, ArithmeticError) as exc:
            messagebox.showerror("Invalid entry", str(exc), parent=root)

    def remove_entry() -> None:
        selected = table.selection()
        for index in sorted((table.index(row) for row in selected), reverse=True):
            del products[index]
        ProductStore(company(), "products" if kind == "Goods" else "services",
                     company_store).save_all(products)
        refresh()

    company_box.bind("<<ComboboxSelected>>", lambda _event: refresh())
    buttons = ttk.Frame(root)
    buttons.pack(fill="x", padx=10, pady=(0, 10))
    ttk.Button(buttons, text=f"Add {kind[:-1]}", command=add_entry).pack(side="left")
    ttk.Button(buttons, text="Remove selected", command=remove_entry).pack(side="left", padx=6)
    refresh()
    if not embedded and root is not tk._default_root:
        root.transient(tk._default_root)
    if not embedded:
        root.mainloop()
