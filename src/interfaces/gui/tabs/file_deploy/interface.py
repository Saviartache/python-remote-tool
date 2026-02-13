"""File deploy tab — UI layout."""

import tkinter as tk
from tkinter import ttk, filedialog

from src.config.constants import DEPLOY_DESTINATIONS, INSTALL_DEFAULT_DIR, INSTALL_DEFAULT_ENTRYPOINT
from src.config.settings import settings
from src.interfaces.gui.components.ad_picker import ADPathPicker
from src.interfaces.gui.components.scrollable_frame import create_scrollable_column
from src.interfaces.gui.theme import CrystalVioletTheme


class FileDeployInterfaceMixin:
    def setup_ui(self):
        container = ttk.Frame(self.frame, padding=10)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=2)
        container.columnconfigure(1, weight=3)
        container.columnconfigure(2, weight=3)
        container.rowconfigure(0, weight=1)

        left_outer, left_inner = create_scrollable_column(container, "Файл и параметры")
        left_outer.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        middle_outer, middle_inner = create_scrollable_column(container, "Целевые компьютеры")
        middle_outer.grid(row=0, column=1, sticky="nsew", padx=(5, 5))

        right_outer, right_inner = create_scrollable_column(container, "Active Directory")
        right_outer.grid(row=0, column=2, sticky="nsew", padx=(5, 0))

        # --- Left Column ---
        ttk.Label(left_inner, text="Режим:").grid(row=0, column=0, sticky="w")
        self.deploy_mode_var = tk.StringVar(value="copy")
        mode_frame = ttk.Frame(left_inner)
        mode_frame.grid(row=1, column=0, sticky="ew", pady=(0, 5))
        ttk.Radiobutton(mode_frame, text="Копирование", variable=self.deploy_mode_var, value="copy").pack(side="left")
        ttk.Radiobutton(mode_frame, text="Установка", variable=self.deploy_mode_var, value="install").pack(side="left", padx=(10, 0))

        self._setup_copy_frame(left_inner)
        self._setup_install_frame(left_inner)

        self.deploy_btn = ttk.Button(left_inner, text="Запустить рассылку", command=self.run_deploy)
        self.deploy_btn.grid(row=4, column=0, sticky="ew")

        self.deploy_mode_var.trace_add("write", lambda *_: self._update_deploy_mode_ui())
        self.install_source_var.trace_add("write", lambda *_: self._update_install_source_ui())
        self._update_deploy_mode_ui()
        self._update_install_source_ui()

        # --- Middle Column ---
        self._setup_targets_column(middle_inner)

        # --- Right Column ---
        self._setup_ad_column(right_inner)

    # ── Copy Frame ───────────────────────────────────────────────────────

    def _setup_copy_frame(self, parent):
        self.deploy_copy_frame = ttk.LabelFrame(parent, text="Копирование", padding=5)
        self.deploy_copy_frame.grid(row=2, column=0, sticky="ew", pady=(5, 10))
        self.deploy_copy_frame.columnconfigure(0, weight=1)

        ttk.Label(self.deploy_copy_frame, text="Файл:").grid(row=0, column=0, sticky="w")
        self.deploy_file_entry = ttk.Entry(self.deploy_copy_frame)
        self.deploy_file_entry.grid(row=1, column=0, sticky="ew", pady=(0, 5))
        ttk.Button(self.deploy_copy_frame, text="Выбрать файл...", command=self._browse_deploy_file).grid(row=2, column=0, sticky="w", pady=(0, 5))

        ttk.Label(self.deploy_copy_frame, text="Папка:").grid(row=3, column=0, sticky="w")
        self.deploy_folder_entry = ttk.Entry(self.deploy_copy_frame)
        self.deploy_folder_entry.grid(row=4, column=0, sticky="ew", pady=(0, 5))
        ttk.Button(self.deploy_copy_frame, text="Выбрать папку...", command=self._browse_deploy_folder).grid(row=5, column=0, sticky="w", pady=(0, 10))

        self.deploy_local_user_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(self.deploy_copy_frame, text="Ярлык/LocalUser: заменить C:\\Users\\<user>", variable=self.deploy_local_user_var).grid(row=6, column=0, sticky="w", pady=(0, 5))

        self.deploy_auto_install_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(self.deploy_copy_frame, text="Автоустановка .exe после копирования", variable=self.deploy_auto_install_var).grid(row=7, column=0, sticky="w", pady=(0, 5))

        self.deploy_auto_install_admin_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.deploy_copy_frame, text="Автоустановка от имени администратора (SYSTEM)", variable=self.deploy_auto_install_admin_var).grid(row=8, column=0, sticky="w", pady=(0, 10))

        ttk.Label(self.deploy_copy_frame, text="Куда копировать:").grid(row=9, column=0, sticky="w")
        self.deploy_dest_var = tk.StringVar()
        self.deploy_dest_combo = ttk.Combobox(self.deploy_copy_frame, textvariable=self.deploy_dest_var, state="readonly", values=DEPLOY_DESTINATIONS)
        self.deploy_dest_combo.current(0)
        self.deploy_dest_combo.grid(row=10, column=0, sticky="ew", pady=(0, 10))

        ttk.Label(self.deploy_copy_frame, text="Пользовательский путь:").grid(row=11, column=0, sticky="w")
        self.deploy_custom_entry = ttk.Entry(self.deploy_copy_frame)
        self.deploy_custom_entry.grid(row=12, column=0, sticky="ew", pady=(0, 10))

        delete_frame = ttk.Frame(self.deploy_copy_frame)
        delete_frame.grid(row=13, column=0, sticky="ew", pady=(10, 0))
        ttk.Button(delete_frame, text="Очистить файл", command=lambda: self.deploy_file_entry.delete(0, tk.END)).pack(side="left", expand=True, fill="x")
        ttk.Button(delete_frame, text="Очистить папку", command=lambda: self.deploy_folder_entry.delete(0, tk.END)).pack(side="left", padx=(5, 0), expand=True, fill="x")

    # ── Install Frame ────────────────────────────────────────────────────

    def _setup_install_frame(self, parent):
        self.deploy_install_frame = ttk.LabelFrame(parent, text="Установка", padding=5)
        self.deploy_install_frame.grid(row=3, column=0, sticky="ew", pady=(5, 10))
        self.deploy_install_frame.columnconfigure(0, weight=1)

        ttk.Label(self.deploy_install_frame, text="Источник:").grid(row=0, column=0, sticky="w")
        self.install_source_var = tk.StringVar(value="file")
        source_frame = ttk.Frame(self.deploy_install_frame)
        source_frame.grid(row=1, column=0, sticky="ew", pady=(0, 5))
        ttk.Radiobutton(source_frame, text="Файл", variable=self.install_source_var, value="file").pack(side="left")
        ttk.Radiobutton(source_frame, text="Папка", variable=self.install_source_var, value="folder").pack(side="left", padx=(10, 0))
        ttk.Radiobutton(source_frame, text="Файл на удаленном ПК", variable=self.install_source_var, value="remote").pack(side="left", padx=(10, 0))

        ttk.Label(self.deploy_install_frame, text="Файл установки:").grid(row=2, column=0, sticky="w")
        self.install_file_entry = ttk.Entry(self.deploy_install_frame)
        self.install_file_entry.grid(row=3, column=0, sticky="ew", pady=(0, 5))
        self.install_file_btn = ttk.Button(self.deploy_install_frame, text="Выбрать файл...", command=self._browse_install_file)
        self.install_file_btn.grid(row=4, column=0, sticky="w", pady=(0, 5))

        ttk.Label(self.deploy_install_frame, text="Папка установки:").grid(row=5, column=0, sticky="w")
        self.install_folder_entry = ttk.Entry(self.deploy_install_frame)
        self.install_folder_entry.grid(row=6, column=0, sticky="ew", pady=(0, 5))
        self.install_folder_btn = ttk.Button(self.deploy_install_frame, text="Выбрать папку...", command=self._browse_install_folder)
        self.install_folder_btn.grid(row=7, column=0, sticky="w", pady=(0, 5))

        ttk.Label(self.deploy_install_frame, text="Файл на удалённом ПК:").grid(row=8, column=0, sticky="w")
        self.install_remote_entry = ttk.Entry(self.deploy_install_frame)
        self.install_remote_entry.grid(row=9, column=0, sticky="ew", pady=(0, 5))

        ttk.Label(self.deploy_install_frame, text="Папка установки на удалённом ПК:").grid(row=10, column=0, sticky="w")
        self.install_dest_entry = ttk.Entry(self.deploy_install_frame)
        self.install_dest_entry.grid(row=11, column=0, sticky="ew", pady=(0, 5))
        self.install_dest_entry.insert(0, INSTALL_DEFAULT_DIR)

        ttk.Label(self.deploy_install_frame, text="Файл запуска (для папки):").grid(row=12, column=0, sticky="w")
        self.install_entrypoint_entry = ttk.Entry(self.deploy_install_frame)
        self.install_entrypoint_entry.grid(row=13, column=0, sticky="ew", pady=(0, 5))
        self.install_entrypoint_entry.insert(0, INSTALL_DEFAULT_ENTRYPOINT)

        ttk.Label(self.deploy_install_frame, text="Аргументы установки:").grid(row=14, column=0, sticky="w")
        self.install_args_entry = ttk.Entry(self.deploy_install_frame)
        self.install_args_entry.grid(row=15, column=0, sticky="ew", pady=(0, 5))

        self.install_admin_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.deploy_install_frame, text="Запускать от имени администратора (SYSTEM)", variable=self.install_admin_var).grid(row=16, column=0, sticky="w", pady=(0, 5))

        ttk.Label(self.deploy_install_frame, text="Использовать:").grid(row=17, column=0, sticky="w")
        self.install_psexec_choice_var = tk.StringVar(value="auto")
        ttk.Combobox(self.deploy_install_frame, textvariable=self.install_psexec_choice_var, state="readonly", values=["auto", "psexec64", "psexec"]).grid(row=18, column=0, sticky="ew", pady=(0, 5))

        self.install_ping_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.deploy_install_frame, text="Проверять доступность (ping)", variable=self.install_ping_var).grid(row=19, column=0, sticky="w", pady=(0, 5))

        self.install_skip_offline_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.deploy_install_frame, text="Пропускать недоступные ПК", variable=self.install_skip_offline_var).grid(row=20, column=0, sticky="w", pady=(0, 5))

        self.install_confirm_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.deploy_install_frame, text="Подтверждать установку", variable=self.install_confirm_var).grid(row=21, column=0, sticky="w", pady=(0, 5))

    # ── Targets Column ───────────────────────────────────────────────────

    def _setup_targets_column(self, parent):
        ttk.Label(parent, text="Список компьютеров:").grid(row=0, column=0, sticky="w")

        tree_frame = ttk.Frame(parent)
        tree_frame.grid(row=1, column=0, sticky="nsew")

        tree_scroll_y = ttk.Scrollbar(tree_frame, orient="vertical")
        tree_scroll_y.pack(side="right", fill="y")
        tree_scroll_x = ttk.Scrollbar(tree_frame, orient="horizontal")
        tree_scroll_x.pack(side="bottom", fill="x")

        self.deploy_targets_list = ttk.Treeview(
            tree_frame, columns=("computer", "manager"), show="headings",
            selectmode="extended", height=14,
            yscrollcommand=tree_scroll_y.set, xscrollcommand=tree_scroll_x.set,
        )
        self.deploy_targets_list.heading("computer", text="Компьютер")
        self.deploy_targets_list.heading("manager", text="Менеджер")
        self.deploy_targets_list.column("computer", width=150, minwidth=100)
        self.deploy_targets_list.column("manager", width=200, minwidth=100)
        tree_scroll_y.config(command=self.deploy_targets_list.yview)
        tree_scroll_x.config(command=self.deploy_targets_list.xview)
        self.deploy_targets_list.pack(side="left", fill="both", expand=True)
        self.targets_manager.register(self.deploy_targets_list)

        btns = ttk.Frame(parent)
        btns.grid(row=2, column=0, sticky="ew", pady=(5, 0))
        btns.columnconfigure(0, weight=1)
        btns.columnconfigure(1, weight=1)
        btns.columnconfigure(2, weight=1)
        ttk.Button(btns, text="Удалить выбранные", command=self.targets_manager.remove_selected).grid(row=0, column=0, sticky="ew", padx=(0, 2))
        ttk.Button(btns, text="Очистить", command=self.targets_manager.clear).grid(row=0, column=1, sticky="ew", padx=(2, 2))
        ttk.Button(btns, text="Экспорт списка", command=self.export_targets_shared).grid(row=0, column=2, sticky="ew", padx=(2, 0))

        add_frame = ttk.Frame(parent)
        add_frame.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        add_frame.columnconfigure(0, weight=1)
        ttk.Label(add_frame, text="Добавить вручную (имя ПК):").grid(row=0, column=0, sticky="w")
        self.deploy_computer_entry = ttk.Entry(add_frame)
        self.deploy_computer_entry.grid(row=1, column=0, sticky="ew", pady=(0, 5))
        add_btns = ttk.Frame(add_frame)
        add_btns.grid(row=2, column=0, sticky="ew")
        ttk.Button(add_btns, text="Добавить", command=lambda: self.add_manual_target(self.deploy_computer_entry)).pack(side="left", expand=True, fill="x")
        ttk.Button(add_btns, text="Импорт .txt", command=self.import_targets_shared).pack(side="left", padx=(5, 0), expand=True, fill="x")

    # ── AD Column ────────────────────────────────────────────────────────

    def _setup_ad_column(self, parent):
        ad_creds = ttk.Frame(parent, padding=0)
        ad_creds.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        ad_creds.columnconfigure(0, weight=1)
        ad_creds.columnconfigure(1, weight=1)
        ad_creds.columnconfigure(2, weight=1)

        ttk.Label(ad_creds, text="Домен:").grid(row=0, column=0, sticky="w")
        self.ad_domain_entry = ttk.Entry(ad_creds)
        self.ad_domain_entry.grid(row=1, column=0, sticky="ew", padx=(0, 5))
        self.ad_domain_entry.insert(0, settings.ad_default_domain)

        ttk.Label(ad_creds, text="Пользователь:").grid(row=0, column=1, sticky="w")
        self.ad_user_entry = ttk.Entry(ad_creds)
        self.ad_user_entry.grid(row=1, column=1, sticky="ew", padx=(5, 5))

        ttk.Label(ad_creds, text="Пароль:").grid(row=0, column=2, sticky="w")
        self.ad_password_entry = ttk.Entry(ad_creds, show="*")
        self.ad_password_entry.grid(row=1, column=2, sticky="ew", padx=(5, 0))

        self.ad_use_ntlm_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(parent, text="Использовать NTLM (может требовать MD4)", variable=self.ad_use_ntlm_var).grid(row=1, column=0, sticky="w", pady=(0, 5))

        ttk.Label(parent, text="Путь поиска (Base DN):").grid(row=2, column=0, sticky="w")
        self.ad_base_dn_entry = ttk.Entry(parent)
        self.ad_base_dn_entry.grid(row=3, column=0, sticky="ew", pady=(0, 5))
        self.ad_base_dn_entry.insert(0, settings.ad_default_base_dn)
        ttk.Button(parent, text="Выбрать путь...", command=self._open_ad_path_picker).grid(row=4, column=0, sticky="w", pady=(0, 5))

        ad_btn_frame = ttk.Frame(parent)
        ad_btn_frame.grid(row=5, column=0, sticky="ew", pady=(0, 5))
        self.ad_load_btn = ttk.Button(ad_btn_frame, text="Загрузить из AD", command=self.load_ad_computers)
        self.ad_load_btn.pack(side="left", expand=True, fill="x")
        ttk.Button(ad_btn_frame, text="Добавить выбранные", command=self.add_selected_ad_shared).pack(side="left", padx=(5, 0), expand=True, fill="x")

        ttk.Label(parent, text="Доступные компьютеры (AD):").grid(row=6, column=0, sticky="w")

        ad_tree_frame = ttk.Frame(parent)
        ad_tree_frame.grid(row=7, column=0, sticky="nsew")
        ad_scroll_y = ttk.Scrollbar(ad_tree_frame, orient="vertical")
        ad_scroll_y.pack(side="right", fill="y")
        ad_scroll_x = ttk.Scrollbar(ad_tree_frame, orient="horizontal")
        ad_scroll_x.pack(side="bottom", fill="x")

        self.ad_available_list = ttk.Treeview(
            ad_tree_frame, columns=("computer", "manager"), show="headings",
            selectmode="extended", height=14,
            yscrollcommand=ad_scroll_y.set, xscrollcommand=ad_scroll_x.set,
        )
        self.ad_available_list.heading("computer", text="Компьютер")
        self.ad_available_list.heading("manager", text="Менеджер")
        self.ad_available_list.column("computer", width=150, minwidth=100)
        self.ad_available_list.column("manager", width=200, minwidth=100)
        ad_scroll_y.config(command=self.ad_available_list.yview)
        ad_scroll_x.config(command=self.ad_available_list.xview)
        self.ad_available_list.pack(side="left", fill="both", expand=True)
        self.ad_manager.register(self.ad_available_list)

    # ── UI state toggles ─────────────────────────────────────────────────

    def _update_deploy_mode_ui(self):
        if self.deploy_mode_var.get() == "install":
            self.deploy_copy_frame.grid_remove()
            self.deploy_install_frame.grid()
            self.deploy_btn.configure(text="Запустить установку")
        else:
            self.deploy_install_frame.grid_remove()
            self.deploy_copy_frame.grid()
            self.deploy_btn.configure(text="Запустить рассылку")

    def _update_install_source_ui(self):
        source = self.install_source_var.get()
        for w in [self.install_file_entry, self.install_file_btn]:
            w.configure(state="normal" if source == "file" else "disabled")
        for w in [self.install_folder_entry, self.install_folder_btn, self.install_entrypoint_entry]:
            w.configure(state="normal" if source == "folder" else "disabled")
        self.install_remote_entry.configure(state="normal" if source == "remote" else "disabled")
        self.install_dest_entry.configure(state="normal" if source in ["file", "folder"] else "disabled")

    # ── Browse helpers ───────────────────────────────────────────────────

    def _browse_deploy_file(self):
        path = filedialog.askopenfilename(title="Выберите файл", filetypes=[("All files", "*.*")])
        if path:
            self.deploy_file_entry.delete(0, tk.END)
            self.deploy_file_entry.insert(0, path)

    def _browse_deploy_folder(self):
        path = filedialog.askdirectory(title="Выберите папку")
        if path:
            self.deploy_folder_entry.delete(0, tk.END)
            self.deploy_folder_entry.insert(0, path)

    def _browse_install_file(self):
        path = filedialog.askopenfilename(title="Выберите установочный файл", filetypes=[("All files", "*.*")])
        if path:
            self.install_file_entry.delete(0, tk.END)
            self.install_file_entry.insert(0, path)

    def _browse_install_folder(self):
        path = filedialog.askdirectory(title="Выберите установочную папку")
        if path:
            self.install_folder_entry.delete(0, tk.END)
            self.install_folder_entry.insert(0, path)

    def _open_ad_path_picker(self):
        ADPathPicker(
            self.root,
            self.ad_domain_entry.get().strip(),
            self.ad_user_entry.get().strip(),
            self.ad_password_entry.get(),
            self.ad_base_dn_entry.get().strip(),
            bool(self.ad_use_ntlm_var.get()),
            lambda dn: (self.ad_base_dn_entry.delete(0, tk.END), self.ad_base_dn_entry.insert(0, dn)),
        ).show()
