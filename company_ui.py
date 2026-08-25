"""Company management window."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from company import Company, CompanyStore


def launch_company_gui(parent: tk.Misc | None = None) -> None:
    embedded = parent is not None
    root = ttk.Frame(parent, padding=4) if embedded else (tk.Toplevel() if tk._default_root else tk.Tk())
    if embedded:
        root.pack(fill="both", expand=True)
    else:
        root.title("Companies")
        root.geometry("980x560")
        root.minsize(800, 450)
    store = CompanyStore()
    companies = store.list_companies()
    selected: Company | None = None

    table = ttk.Treeview(root, columns=("code", "name", "city"), show="headings")
    for column, title, width in (("code", "Code", 120), ("name", "Company name", 350),
                                 ("city", "City", 250)):
        table.heading(column, text=title)
        table.column(column, width=width, anchor="w")
    table.pack(fill="both", expand=True, padx=10, pady=(10, 5))

    def refresh() -> None:
        table.delete(*table.get_children())
        for company in companies:
            table.insert("", tk.END, values=(company.code, company.name, company.city))

    def edit_company(existing: Company | None = None) -> None:
        dialog = tk.Toplevel(root)
        dialog.title("Company details")
        dialog.transient(root)
        fields = (
            ("Code", "code"), ("Region", "region"), ("Name", "name"), ("Owner", "owner"),
            ("Company city", "city"), ("Invoice city", "invoice_city"), ("Address", "address"),
            ("Bank account", "bank_account"), ("ID number", "id_number"),
            ("VAT number", "vat_number"), ("Contact", "contact"), ("Currency", "currency"),
        )
        values = {key: tk.StringVar(value=getattr(existing, key, "")) for _, key in fields}
        for row, (label, key) in enumerate(fields):
            ttk.Label(dialog, text=label).grid(row=row, column=0, sticky="w", padx=8, pady=3)
            ttk.Entry(dialog, textvariable=values[key], width=42).grid(
                row=row, column=1, sticky="ew", padx=8, pady=3
            )
        vat_payer = tk.BooleanVar(value=bool(getattr(existing, "vat_payer", False)))
        ttk.Checkbutton(dialog, text="VAT payer", variable=vat_payer).grid(
            row=len(fields), column=1, sticky="w", padx=8, pady=5
        )

        def save() -> None:
            code, name = values["code"].get().strip(), values["name"].get().strip()
            if not code or not name:
                messagebox.showerror("Invalid company", "Code and name are required.", parent=dialog)
                return
            company = Company(
                **{key: values[key].get().strip() for _, key in fields if key not in ("vat_payer",)},
                vat_payer=vat_payer.get(),
            )
            duplicate = next((item for item in companies
                              if item.code == company.code and item is not existing), None)
            if duplicate:
                messagebox.showerror("Invalid company", "Company code already exists.", parent=dialog)
                return
            try:
                store.save(company, existing.code if existing else None)
            except OSError as exc:
                messagebox.showerror("Cannot save company", str(exc), parent=dialog)
                return
            if existing:
                companies[companies.index(existing)] = company
            else:
                companies.append(company)
            refresh()
            dialog.destroy()

        ttk.Button(dialog, text="Save", command=save).grid(
            row=len(fields) + 1, column=1, sticky="e", padx=8, pady=8
        )
        dialog.columnconfigure(1, weight=1)

    def selected_company() -> Company | None:
        rows = table.selection()
        if not rows:
            return None
        return companies[table.index(rows[0])]

    def edit_selected() -> None:
        company = selected_company()
        if company:
            edit_company(company)

    def delete_selected() -> None:
        company = selected_company()
        if not company:
            return
        if not messagebox.askyesno("Delete company",
                                   f"Delete {company.name} and all its data?", parent=root):
            return
        try:
            store.delete(company)
        except OSError as exc:
            messagebox.showerror("Cannot delete company", str(exc), parent=root)
            return
        companies.remove(company)
        refresh()

    buttons = ttk.Frame(root)
    buttons.pack(fill="x", padx=10, pady=(0, 10))
    ttk.Button(buttons, text="Add company", command=edit_company).pack(side="left")
    ttk.Button(buttons, text="Edit selected", command=edit_selected).pack(side="left", padx=6)
    ttk.Button(buttons, text="Delete selected", command=delete_selected).pack(side="left")
    refresh()
    if not embedded and root is not tk._default_root:
        root.transient(tk._default_root)
    if not embedded:
        root.mainloop()
