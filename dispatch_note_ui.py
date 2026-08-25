"""Dispatch note editor using isolated document storage."""

from __future__ import annotations

import tkinter as tk

from invoice_ui import launch_invoice_gui


def launch_dispatch_note_gui(parent: tk.Misc | None = None,
                             on_close=None, existing=None) -> None:
    launch_invoice_gui(parent, on_close, existing, "Dispatch note", "dispatch_notes")
