"""Crystal Violet theme for tkinter / ttk widgets."""

import tkinter as tk
from tkinter import ttk


class CrystalVioletTheme:
    """Theme definition based on Crystal Violet palette."""

    COLORS = {
        "black": "#0A0A14",
        "red": "#E63232",
        "green": "#32CD87",
        "yellow": "#EBA041",
        "blue": "#5050E6",
        "purple": "#6E14EB",
        "cyan": "#2DB9E6",
        "white": "#D2D2D2",
        "brightBlack": "#363B54",
        "brightRed": "#F7768E",
        "brightGreen": "#41A6B5",
        "brightYellow": "#E0AF68",
        "brightBlue": "#7AA2F7",
        "brightPurple": "#BB9AF7",
        "brightCyan": "#7DCFFF",
        "brightWhite": "#ACB0D0",
        "background": "#1E1423",
        "foreground": "#737DA0",
        "selectionBackground": "#5050E6",
        "cursorColor": "#2DB9E6",
    }

    @classmethod
    def apply_theme(cls, root: tk.Tk) -> None:
        style = ttk.Style(root)

        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        bg = cls.COLORS["background"]
        fg = cls.COLORS["foreground"]
        select_bg = cls.COLORS["selectionBackground"]
        select_fg = cls.COLORS["white"]

        root.configure(background=bg)

        # General
        style.configure(
            ".",
            background=bg, foreground=fg,
            fieldbackground=cls.COLORS["black"],
            troughcolor=cls.COLORS["brightBlack"],
            selectbackground=select_bg, selectforeground=select_fg,
            borderwidth=1, focuscolor=cls.COLORS["cyan"],
        )

        # Frame / LabelFrame
        style.configure("TFrame", background=bg)
        style.configure(
            "TLabelframe", background=bg,
            foreground=cls.COLORS["brightPurple"],
            bordercolor=cls.COLORS["brightBlack"],
        )
        style.configure(
            "TLabelframe.Label", background=bg,
            foreground=cls.COLORS["brightPurple"],
        )

        # Label
        style.configure("TLabel", background=bg, foreground=fg)

        # Button
        style.configure(
            "TButton",
            background=cls.COLORS["brightBlack"],
            foreground=cls.COLORS["white"],
            borderwidth=0, focusthickness=3,
            focuscolor=cls.COLORS["purple"],
            width=20, anchor="center", relief="flat",
        )
        style.map(
            "TButton",
            background=[("active", cls.COLORS["purple"]), ("pressed", cls.COLORS["blue"])],
            foreground=[("active", cls.COLORS["white"])],
        )

        # Radiobutton
        style.configure(
            "TRadiobutton", background=bg, foreground=fg,
            indicatorcolor=cls.COLORS["black"], indicatorrelief="flat", padding=5,
        )
        style.map(
            "TRadiobutton",
            indicatorcolor=[("selected", cls.COLORS["purple"]), ("active", cls.COLORS["brightPurple"])],
            background=[("active", bg)],
        )

        # Checkbutton
        style.configure(
            "TCheckbutton", background=bg, foreground=fg,
            indicatorcolor=cls.COLORS["black"], indicatorrelief="flat", padding=5,
        )
        style.map(
            "TCheckbutton",
            indicatorcolor=[("selected", cls.COLORS["purple"]), ("active", cls.COLORS["brightPurple"])],
            background=[("active", bg)],
        )

        # Combobox
        style.configure(
            "TCombobox",
            fieldbackground=cls.COLORS["black"],
            background=cls.COLORS["brightBlack"],
            foreground=cls.COLORS["white"],
            arrowcolor=cls.COLORS["white"],
            borderwidth=1,
            selectbackground=cls.COLORS["selectionBackground"],
            selectforeground=cls.COLORS["white"],
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", cls.COLORS["black"]), ("disabled", bg)],
            selectbackground=[("readonly", cls.COLORS["selectionBackground"])],
            selectforeground=[("readonly", cls.COLORS["white"])],
            background=[("active", cls.COLORS["brightPurple"]), ("pressed", cls.COLORS["blue"])],
            foreground=[("active", cls.COLORS["white"]), ("readonly", cls.COLORS["white"])],
        )

        root.option_add("*TCombobox*Listbox.background", cls.COLORS["black"])
        root.option_add("*TCombobox*Listbox.foreground", cls.COLORS["white"])
        root.option_add("*TCombobox*Listbox.selectBackground", cls.COLORS["selectionBackground"])
        root.option_add("*TCombobox*Listbox.selectForeground", cls.COLORS["white"])
        root.option_add("*TCombobox*Listbox.font", "TkDefaultFont")

        # Treeview
        style.configure(
            "Treeview",
            background=cls.COLORS["black"],
            foreground=cls.COLORS["white"],
            fieldbackground=cls.COLORS["black"],
            borderwidth=0,
        )
        style.configure(
            "Treeview.Heading",
            background=cls.COLORS["brightBlack"],
            foreground=cls.COLORS["white"],
            borderwidth=1, relief="flat",
        )
        style.map(
            "Treeview",
            background=[("selected", cls.COLORS["selectionBackground"])],
            foreground=[("selected", cls.COLORS["white"])],
        )

        # Entry
        style.configure(
            "TEntry",
            fieldbackground=cls.COLORS["black"],
            foreground=cls.COLORS["white"],
            insertcolor=cls.COLORS["cursorColor"],
            borderwidth=1, bordercolor=cls.COLORS["brightBlack"],
        )

        # Notebook
        style.configure("TNotebook", background=bg, tabmargins=[2, 5, 2, 0])
        style.configure(
            "TNotebook.Tab",
            background=cls.COLORS["brightBlack"],
            foreground=cls.COLORS["foreground"],
            padding=[5, 5], borderwidth=0, width=20, anchor="center",
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", cls.COLORS["purple"]), ("active", cls.COLORS["brightPurple"])],
            foreground=[("selected", cls.COLORS["white"]), ("active", cls.COLORS["white"])],
            padding=[("selected", [5, 5]), ("active", [5, 5])],
        )

        # Scrollbars
        for orient in ("Vertical", "Horizontal"):
            style.configure(
                f"{orient}.TScrollbar",
                background=cls.COLORS["brightBlack"],
                troughcolor=bg, bordercolor=bg,
                arrowcolor=cls.COLORS["white"],
                relief="flat", borderwidth=0,
            )
            style.map(
                f"{orient}.TScrollbar",
                background=[("active", cls.COLORS["purple"]), ("pressed", cls.COLORS["blue"])],
            )

    @classmethod
    def apply_to_text_widget(cls, widget: tk.Text) -> None:
        widget.configure(
            background=cls.COLORS["black"],
            foreground=cls.COLORS["white"],
            insertbackground=cls.COLORS["cursorColor"],
            selectbackground=cls.COLORS["selectionBackground"],
            selectforeground=cls.COLORS["white"],
            blockcursor=False, padx=5, pady=5, borderwidth=0,
            highlightthickness=1,
            highlightbackground=cls.COLORS["brightBlack"],
            highlightcolor=cls.COLORS["purple"],
        )

    @classmethod
    def apply_to_listbox(cls, widget: tk.Listbox) -> None:
        widget.configure(
            background=cls.COLORS["black"],
            foreground=cls.COLORS["white"],
            selectbackground=cls.COLORS["selectionBackground"],
            selectforeground=cls.COLORS["white"],
            borderwidth=0, highlightthickness=1,
            highlightbackground=cls.COLORS["brightBlack"],
            highlightcolor=cls.COLORS["purple"],
            relief="flat",
        )
