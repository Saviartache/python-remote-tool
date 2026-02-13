"""AD path picker dialog."""

import tkinter as tk
from tkinter import ttk, messagebox

from src.infrastructure.ad_service import (
    build_base_dn_from_selected,
    list_child_ous,
    open_ad_connection,
)
from src.interfaces.gui.theme import CrystalVioletTheme


class ADPathPicker:
    """Modal dialog for browsing Active Directory OU tree."""

    def __init__(
        self, parent, domain, username, password, base_dn, use_ntlm, on_select_callback
    ):
        self.parent = parent
        self.domain = domain
        self.username = username
        self.password = password
        self.base_dn = base_dn
        self.use_ntlm = use_ntlm
        self.on_select_callback = on_select_callback
        self.conn = None

    def show(self):
        if not self.domain:
            messagebox.showerror("AD", "Укажите домен")
            return
        if not self.username or not self.password:
            messagebox.showerror("AD", "Укажите пользователя и пароль")
            return
        if not self.base_dn:
            messagebox.showerror("AD", "Укажите базовый DN")
            return

        self.picker = tk.Toplevel(self.parent)
        self.picker.title("Выбор пути AD")
        self.picker.geometry("600x500")
        self.picker.configure(background=CrystalVioletTheme.COLORS["background"])

        self.tree = ttk.Treeview(
            self.picker, columns=("dn",), show="tree", selectmode="extended",
        )
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)

        button_frame = ttk.Frame(self.picker)
        button_frame.pack(fill="x", padx=10, pady=(0, 10))
        self.use_btn = ttk.Button(
            button_frame, text="Использовать", state="disabled",
            command=self.apply_selection,
        )
        self.use_btn.pack(side="left")
        ttk.Button(button_frame, text="Отмена", command=self.picker.destroy).pack(side="right")

        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.tree.bind("<<TreeviewOpen>>", self.on_open)
        self.picker.protocol("WM_DELETE_WINDOW", self.on_close)

        try:
            self.conn = open_ad_connection(
                domain=self.domain, username=self.username,
                password=self.password, use_ntlm=self.use_ntlm,
            )
            root_id = self.tree.insert("", "end", text=self.base_dn, values=(self.base_dn,))
            self.tree.insert(root_id, "end", text="...", values=("__placeholder__",))
        except Exception as e:
            self.picker.destroy()
            messagebox.showerror("AD", f"Ошибка подключения: {e}")

    def on_select(self, event):
        self.use_btn.configure(state="normal" if self.tree.selection() else "disabled")

    def add_children(self, node_id, node_dn):
        try:
            children_dns = list_child_ous(self.conn, node_dn)
        except Exception as e:
            messagebox.showerror("AD", f"Ошибка чтения OU: {e}")
            return
        for child_dn in children_dns:
            label = child_dn.split(",", 1)[0]
            child_id = self.tree.insert(node_id, "end", text=label, values=(child_dn,))
            self.tree.insert(child_id, "end", text="...", values=("__placeholder__",))

    def on_open(self, event):
        item_id = self.tree.focus()
        if not item_id:
            return
        values = self.tree.item(item_id, "values")
        if not values:
            return
        dn = values[0]
        children = self.tree.get_children(item_id)
        if len(children) == 1 and self.tree.item(children[0], "values")[0] == "__placeholder__":
            self.tree.delete(children[0])
            self.add_children(item_id, dn)

    def apply_selection(self):
        selected = self.tree.selection()
        if not selected:
            return
        selected_dns = [self.tree.item(sid, "values")[0] for sid in selected]
        dn_value = build_base_dn_from_selected(self.base_dn, selected_dns)
        self.on_select_callback(dn_value)
        self.picker.destroy()

    def on_close(self):
        try:
            if self.conn:
                self.conn.unbind()
        except Exception:
            pass
        self.picker.destroy()
