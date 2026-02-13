"""GUI log panel (satisfies the ILogger protocol)."""

import tkinter as tk
from tkinter import ttk

from src.interfaces.gui.theme import CrystalVioletTheme


class GUILogger:
    """Themed text log area that can be used as an ILogger."""

    def __init__(self, parent_frame: tk.Misc) -> None:
        self.frame = ttk.LabelFrame(parent_frame, text="Лог операций")
        self.frame.pack(fill="both", expand=False, padx=10, pady=5)

        self.text_container = ttk.Frame(self.frame)
        self.text_container.pack(fill="both", expand=True, padx=5, pady=5)

        self.scrollbar = ttk.Scrollbar(self.text_container, orient="vertical")
        self.scrollbar.pack(side="right", fill="y")

        self.log_area = tk.Text(
            self.text_container, height=10, state="disabled",
            yscrollcommand=self.scrollbar.set,
        )
        self.log_area.pack(side="left", fill="both", expand=True)
        self.scrollbar.configure(command=self.log_area.yview)

        CrystalVioletTheme.apply_to_text_widget(self.log_area)

        self.log_area.tag_configure("blue", foreground="blue")
        self.log_area.tag_configure("green", foreground="darkgreen")
        self.log_area.tag_configure("red", foreground="red")
        self.log_area.tag_configure("grey", foreground="gray")
        self.log_area.tag_configure("orange", foreground="orange")

    def log(self, message: str, level: str = "info") -> None:
        level_ru = {
            "info": "ИНФО",
            "blue": "СТАРТ",
            "green": "УСПЕХ",
            "red": "ОШИБКА",
            "grey": "ИНФО",
            "orange": "ВНИМАНИЕ",
        }.get(level, level.upper())

        def append() -> None:
            self.log_area.configure(state="normal")
            self.log_area.insert(tk.END, f"[{level_ru}] ", level)
            self.log_area.insert(tk.END, f"{message}\n")
            self.log_area.configure(state="disabled")
            self.log_area.see(tk.END)

        self.log_area.after(0, append)
