"""Shared state managers for Treeview widgets across tabs."""

import tkinter as tk
from tkinter import ttk
from typing import Dict, List, Optional


class SharedTreeviewManager:
    """Synchronises Treeview widgets with computer-name / manager columns."""

    def __init__(self) -> None:
        self.treeviews: List[ttk.Treeview] = []

    def register(self, treeview: ttk.Treeview) -> None:
        if treeview not in self.treeviews:
            self.treeviews.append(treeview)

    # ── Mutation ─────────────────────────────────────────────────────────

    def append(self, items: list) -> None:
        for tv in self.treeviews:
            self._append_to(tv, items)

    def _append_to(self, treeview: ttk.Treeview, items: list) -> None:
        existing = set()
        for item_id in treeview.get_children():
            vals = treeview.item(item_id, "values")
            if vals:
                existing.add(vals[0])

        for item in items:
            if isinstance(item, dict):
                name = item.get("name", "")
                manager = item.get("manager", "")
            else:
                name = str(item)
                manager = ""
            if name and name not in existing:
                treeview.insert("", tk.END, values=(name, manager))
                existing.add(name)

    def remove_selected(self) -> None:
        names = set()
        for tv in self.treeviews:
            for item_id in tv.selection():
                vals = tv.item(item_id, "values")
                if vals:
                    names.add(vals[0])
        if not names:
            return
        for tv in self.treeviews:
            for item_id in tv.get_children():
                vals = tv.item(item_id, "values")
                if vals and vals[0] in names:
                    tv.delete(item_id)

    def clear(self) -> None:
        for tv in self.treeviews:
            for item_id in tv.get_children():
                tv.delete(item_id)

    def set_items(self, items: list) -> None:
        for tv in self.treeviews:
            for item_id in tv.get_children():
                tv.delete(item_id)
            for item in items:
                if isinstance(item, dict):
                    name = item.get("name", "")
                    manager = item.get("manager", "")
                else:
                    name = str(item)
                    manager = ""
                if name:
                    tv.insert("", tk.END, values=(name, manager))

    # ── Queries ──────────────────────────────────────────────────────────

    def get_first_treeview(self) -> Optional[ttk.Treeview]:
        return self.treeviews[0] if self.treeviews else None

    def get_selected_items_from_any(self) -> List[Dict[str, str]]:
        for tv in self.treeviews:
            selected = tv.selection()
            if selected:
                items = []
                for item_id in selected:
                    vals = tv.item(item_id, "values")
                    if vals:
                        items.append({
                            "name": vals[0] if len(vals) > 0 else "",
                            "manager": vals[1] if len(vals) > 1 else "",
                        })
                return items
        return []

    def get_all_items(self) -> List[Dict[str, str]]:
        tv = self.get_first_treeview()
        if not tv:
            return []
        items = []
        for item_id in tv.get_children():
            vals = tv.item(item_id, "values")
            if vals:
                items.append({
                    "name": vals[0] if len(vals) > 0 else "",
                    "manager": vals[1] if len(vals) > 1 else "",
                })
        return items

    def get_computer_names(self) -> List[str]:
        tv = self.get_first_treeview()
        if not tv:
            return []
        return [
            tv.item(iid, "values")[0]
            for iid in tv.get_children()
            if tv.item(iid, "values")
        ]
