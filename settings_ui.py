"""Application settings window."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from settings import LANGUAGES, SettingsStore


def launch_settings_gui(parent: tk.Misc) -> None:
    root = ttk.Frame(parent, padding=20)
    root.pack(fill="both", expand=True)
    ttk.Label(root, text="Settings", font=("Segoe UI", 18, "bold")).pack(anchor="w")
    ttk.Label(root, text="Language").pack(anchor="w", pady=(20, 4))
    language = tk.StringVar(value=SettingsStore().language())
    ttk.Combobox(root, textvariable=language, values=list(LANGUAGES),
                 state="readonly", width=24).pack(anchor="w")

    def save() -> None:
        try:
            SettingsStore().save_language(language.get())
            messagebox.showinfo("Settings", "Language saved. Restart the application to apply it.",
                                parent=root)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Settings", str(exc), parent=root)

    ttk.Button(root, text="Save", command=save).pack(anchor="w", pady=15)
