"""Quote editor using the invoice editor workflow and separate storage."""

from __future__ import annotations

import tkinter as tk

from invoice_ui import launch_invoice_gui


def launch_quote_gui(parent: tk.Misc | None = None,
                     on_close=None, existing=None) -> None:
    launch_invoice_gui(parent, on_close, existing, "Quote", "quotes")
