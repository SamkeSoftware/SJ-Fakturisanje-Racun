"""Main dashboard window."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from catalog_ui import launch_catalog_gui
from company_ui import launch_company_gui
from customer_ui import launch_customer_gui
from dispatch_list_ui import launch_dispatch_list_gui
from invoice_list_ui import launch_invoice_list_gui
from quote_list_ui import launch_quote_list_gui
from reports_ui import launch_analysis_gui, launch_reports_gui
from settings import LANGUAGES, SettingsStore
from settings_ui import launch_settings_gui


def launch_gui() -> None:
    root = tk.Tk()
    root.title("SJ Fakturisanje")
    root.geometry("1100x650")
    root.minsize(800, 500)
    toolbar = ttk.Frame(root, padding=(8, 6))
    toolbar.pack(fill="x")
    keys = ("Company", "Goods", "Services", "Customers", "Invoices", "Quotes",
            "Delivery notes", "Reports", "Analysis", "Settings", "Maintenance", "Help")
    labels = LANGUAGES[SettingsStore().language()]

    banner = tk.Frame(root, bg="#35c4ed", height=58)
    banner.pack(fill="x")
    banner.pack_propagate(False)
    tk.Label(banner, text="SJ FAKTURISANJE", bg="#35c4ed", fg="white",
             font=("Segoe UI", 18, "bold")).pack(anchor="w", padx=18, pady=14)

    view = ttk.Frame(root)
    view.pack(fill="both", expand=True)

    def show_message(message: str) -> None:
        messagebox.showinfo("SJ Fakturisanje", message, parent=root)

    def switch(key: str) -> None:
        for child in view.winfo_children():
            child.destroy()
        if key == "Company":
            launch_company_gui(view)
        elif key == "Goods":
            launch_catalog_gui("Goods", view)
        elif key == "Services":
            launch_catalog_gui("Services", view)
        elif key == "Customers":
            launch_customer_gui(view)
        elif key == "Invoices":
            launch_invoice_list_gui(view)
        elif key == "Quotes":
            launch_quote_list_gui(view)
        elif key == "Delivery notes":
            launch_dispatch_list_gui(view)
        elif key == "Reports":
            launch_reports_gui(view)
        elif key == "Analysis":
            launch_analysis_gui(view)
        elif key == "Settings":
            launch_settings_gui(view)
        else:
            show_message("This section is not implemented yet.")

    for key in keys:
        ttk.Button(toolbar, text=labels[key], command=lambda item=key: switch(item),
                   width=13).pack(side="left", padx=2)

    content = ttk.Frame(view, padding=24)
    content.pack(fill="both", expand=True)
    ttk.Label(content, text="Dobrodosli u SJ Fakturisanje",
              font=("Segoe UI", 22, "bold")).pack(anchor="nw", pady=(50, 8))
    ttk.Label(content, text="Izaberite opciju iz gornjeg menija.",
              font=("Segoe UI", 11)).pack(anchor="nw")
    ttk.Label(root, text="Spremno", anchor="w", relief="sunken").pack(fill="x", side="bottom")
    root.mainloop()
