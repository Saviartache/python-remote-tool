"""Scrollable column helper for tab layouts."""

import tkinter as tk
from tkinter import ttk

from src.interfaces.gui.theme import CrystalVioletTheme


def create_scrollable_column(parent: tk.Widget, title: str):
    """Returns ``(outer_frame, inner_frame)`` with vertical scrolling."""
    outer = ttk.LabelFrame(parent, text=title, padding=5)
    canvas = tk.Canvas(
        outer, highlightthickness=0,
        background=CrystalVioletTheme.COLORS["background"],
    )
    scrollbar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)

    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    inner = ttk.Frame(canvas)
    inner.columnconfigure(0, weight=1)
    window = canvas.create_window((0, 0), window=inner, anchor="nw")

    def on_inner_configure(event):
        canvas.configure(scrollregion=canvas.bbox("all"))

    def on_canvas_configure(event):
        canvas.itemconfigure(window, width=event.width)

    inner.bind("<Configure>", on_inner_configure)
    canvas.bind("<Configure>", on_canvas_configure)

    return outer, inner
