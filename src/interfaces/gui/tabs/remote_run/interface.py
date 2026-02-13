"""Remote run tab — UI layout."""

import tkinter as tk
from tkinter import ttk, filedialog

from src.config.constants import INSTALL_DEFAULT_DIR, REMOTE_PRESETS
from src.config.settings import settings
from src.interfaces.gui.components.ad_picker import ADPathPicker
from src.interfaces.gui.components.scrollable_frame import create_scrollable_column
from src.interfaces.gui.theme import CrystalVioletTheme


class RemoteRunInterfaceMixin:
    def setup_ui(self):
        container = ttk.Frame(self.frame, padding=10)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=2)
        container.columnconfigure(1, weight=3)
        container.columnconfigure(2, weight=3)
        container.rowconfigure(0, weight=1)

        left_outer, left_inner = create_scrollable_column(container, "Команда и параметры")
        left_outer.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        middle_outer, middle_inner = create_scrollable_column(container, "Целевые компьютеры")
        middle_outer.grid(row=0, column=1, sticky="nsew", padx=(5, 5))

        right_outer, right_inner = create_scrollable_column(container, "Active Directory")
        right_outer.grid(row=0, column=2, sticky="nsew", padx=(5, 0))

        # --- Left Column ---
        left_inner.columnconfigure(0, weight=1)

        ttk.Label(left_inner, text="Команда (путь на удаленном ПК):").grid(row=0, column=0, sticky="w")
        self.remote_command_entry = ttk.Entry(left_inner)
        self.remote_command_entry.grid(row=1, column=0, sticky="ew", pady=(0, 5))

        ttk.Label(left_inner, text="Аргументы:").grid(row=2, column=0, sticky="w")
        self.remote_args_entry = ttk.Entry(left_inner)
        self.remote_args_entry.grid(row=3, column=0, sticky="ew", pady=(0, 10))

        self.remote_multi_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(left_inner, text="Несколько команд (каждая строка отдельно)", variable=self.remote_multi_var).grid(row=4, column=0, sticky="w", pady=(0, 5))

        self.remote_multi_frame = ttk.Frame(left_inner)
        self.remote_multi_frame.grid(row=5, column=0, sticky="ew", pady=(0, 10))

        self.remote_multi_scroll = ttk.Scrollbar(self.remote_multi_frame, orient="vertical")
        self.remote_multi_scroll.pack(side="right", fill="y")
        self.remote_multi_area = tk.Text(self.remote_multi_frame, height=4, state="disabled", yscrollcommand=self.remote_multi_scroll.set)
        self.remote_multi_area.pack(side="left", fill="both", expand=True)
        self.remote_multi_scroll.configure(command=self.remote_multi_area.yview)
        CrystalVioletTheme.apply_to_text_widget(self.remote_multi_area)
        self.remote_multi_area.insert("1.0", "whoami\nhostname\n")

        # Quick Actions
        quick_frame = ttk.LabelFrame(left_inner, text="Быстрые действия", padding=5)
        quick_frame.grid(row=6, column=0, sticky="ew", pady=(0, 10))
        quick_frame.columnconfigure(0, weight=1)

        self.remote_preset_var = tk.StringVar()
        preset_values = list(self.remote_presets.keys())
        self.remote_preset_combo = ttk.Combobox(quick_frame, textvariable=self.remote_preset_var, state="readonly", values=preset_values)
        if preset_values:
            for i, key in enumerate(preset_values):
                if self.remote_presets.get(key) is not None:
                    self.remote_preset_combo.current(i)
                    break
            else:
                self.remote_preset_combo.current(0)
        self.remote_preset_combo.pack(fill="x", pady=(0, 5))

        preset_btns = ttk.Frame(quick_frame)
        preset_btns.pack(fill="x")
        ttk.Button(preset_btns, text="Заполнить", command=self._apply_remote_preset).pack(side="left", expand=True, fill="x", padx=(0, 2))
        ttk.Button(preset_btns, text="Запустить сразу", command=self._run_remote_preset).pack(side="left", expand=True, fill="x", padx=(2, 0))

        # Script Execution
        script_frame = ttk.LabelFrame(left_inner, text="Исполнить скрипт", padding=5)
        script_frame.grid(row=7, column=0, sticky="ew", pady=(0, 10))
        script_frame.columnconfigure(0, weight=1)

        script_top = ttk.Frame(script_frame)
        script_top.pack(fill="x", pady=(0, 5))
        script_top.columnconfigure(0, weight=1)
        self.remote_script_entry = ttk.Entry(script_top)
        self.remote_script_entry.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        ttk.Button(script_top, text="...", width=3, command=self._browse_remote_script).grid(row=0, column=1, sticky="w")

        script_args_frame = ttk.Frame(script_frame)
        script_args_frame.pack(fill="x", pady=(0, 5))
        ttk.Label(script_args_frame, text="Параметры скрипта:").pack(side="left")
        self.remote_script_args_entry = ttk.Entry(script_args_frame)
        self.remote_script_args_entry.pack(side="left", fill="x", expand=True, padx=(5, 0))

        self.remote_script_run_btn = ttk.Button(script_frame, text="Запустить скрипт на удалённых ПК", command=self.run_remote_script)
        self.remote_script_run_btn.pack(fill="x")

        # Local File Run
        file_frame = ttk.LabelFrame(left_inner, text="Запуск локального файла", padding=5)
        file_frame.grid(row=8, column=0, sticky="ew", pady=(0, 10))
        file_frame.columnconfigure(0, weight=1)

        file_top = ttk.Frame(file_frame)
        file_top.pack(fill="x", pady=(0, 5))
        file_top.columnconfigure(0, weight=1)
        self.remote_file_entry = ttk.Entry(file_top)
        self.remote_file_entry.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        ttk.Button(file_top, text="...", width=3, command=self._browse_remote_file).grid(row=0, column=1, sticky="w")

        file_opts = ttk.Frame(file_frame)
        file_opts.pack(fill="x", pady=(0, 5))
        file_opts.columnconfigure(0, weight=1)
        file_opts.columnconfigure(1, weight=1)

        self.remote_copy_before_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(file_opts, text="Копировать", variable=self.remote_copy_before_var).grid(row=0, column=0, sticky="w")
        self.remote_delete_after_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(file_opts, text="Удалить после", variable=self.remote_delete_after_var).grid(row=0, column=1, sticky="w")

        dest_frame = ttk.Frame(file_frame)
        dest_frame.pack(fill="x", pady=(0, 5))
        ttk.Label(dest_frame, text="Папка на удал. ПК:").pack(side="left")
        self.remote_copy_dest_entry = ttk.Entry(dest_frame)
        self.remote_copy_dest_entry.pack(side="left", fill="x", expand=True, padx=(5, 0))
        self.remote_copy_dest_entry.insert(0, INSTALL_DEFAULT_DIR)

        self.remote_file_run_btn = ttk.Button(file_frame, text="Запустить файл на удалённых ПК", command=self.run_remote_file)
        self.remote_file_run_btn.pack(fill="x")

        # Run Buttons
        run_btns = ttk.Frame(left_inner)
        run_btns.grid(row=9, column=0, sticky="ew", pady=(0, 10))
        run_btns.columnconfigure(0, weight=1)
        run_btns.columnconfigure(1, weight=1)
        self.remote_run_btn = ttk.Button(run_btns, text="ЗАПУСТИТЬ", command=self.run_remote_execute)
        self.remote_run_btn.grid(row=0, column=0, sticky="ew", padx=(0, 2))
        self.remote_stop_btn = ttk.Button(run_btns, text="СТОП", command=self.stop_remote_execution, state="disabled")
        self.remote_stop_btn.grid(row=0, column=1, sticky="ew", padx=(2, 0))

        # Execution Options
        opts_frame = ttk.LabelFrame(left_inner, text="Опции запуска", padding=5)
        opts_frame.grid(row=10, column=0, sticky="ew", pady=(0, 10))
        opts_frame.columnconfigure(0, weight=1)
        opts_frame.columnconfigure(1, weight=1)

        self.remote_admin_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(opts_frame, text="От имени SYSTEM (-s)", variable=self.remote_admin_var).grid(row=0, column=0, sticky="w")
        self.remote_elevated_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(opts_frame, text="Повышенные права (-h)", variable=self.remote_elevated_var).grid(row=0, column=1, sticky="w")

        self.remote_interactive_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(opts_frame, text="Интерактивный (-i)", variable=self.remote_interactive_var).grid(row=1, column=0, sticky="w")
        self.remote_detach_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(opts_frame, text="Отсоединить (-d)", variable=self.remote_detach_var).grid(row=1, column=1, sticky="w")

        self.remote_ping_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(opts_frame, text="Проверка ping", variable=self.remote_ping_var).grid(row=2, column=0, sticky="w")
        self.remote_skip_offline_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(opts_frame, text="Пропускать недоступные", variable=self.remote_skip_offline_var).grid(row=2, column=1, sticky="w")

        self.remote_return_output_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(opts_frame, text="Вернуть результат", variable=self.remote_return_output_var).grid(row=3, column=0, columnspan=2, sticky="w")

        wd_frame = ttk.Frame(opts_frame)
        wd_frame.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(5, 0))
        ttk.Label(wd_frame, text="Рабочая папка:").pack(side="left")
        self.remote_workdir_entry = ttk.Entry(wd_frame)
        self.remote_workdir_entry.pack(side="left", fill="x", expand=True, padx=(5, 0))

        misc_frame = ttk.Frame(opts_frame)
        misc_frame.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(5, 0))
        ttk.Label(misc_frame, text="Таймаут (сек):").pack(side="left")
        self.remote_timeout_entry = ttk.Entry(misc_frame, width=5)
        self.remote_timeout_entry.pack(side="left", padx=(5, 10))
        ttk.Label(misc_frame, text="Session ID (для -i):").pack(side="left")
        self.remote_session_id_entry = ttk.Entry(misc_frame, width=5)
        self.remote_session_id_entry.pack(side="left", padx=(5, 10))
        ttk.Label(misc_frame, text="Инструмент:").pack(side="left")
        self.remote_psexec_choice_var = tk.StringVar(value="auto")
        ttk.Combobox(misc_frame, textvariable=self.remote_psexec_choice_var, state="readonly", values=["auto", "psexec64", "psexec"], width=10).pack(side="left", padx=(5, 0))

        self.remote_multi_var.trace_add("write", lambda *_: self._update_remote_mode_ui())
        self._update_remote_mode_ui()

        # --- Middle Column ---
        self._setup_middle_column(middle_inner)

        # --- Right Column ---
        self._setup_right_column(right_inner)

    # ── Middle column (targets) ──────────────────────────────────────────

    def _setup_middle_column(self, parent):
        ttk.Label(parent, text="Список компьютеров:").pack(anchor="w")

        tree_frame = ttk.Frame(parent)
        tree_frame.pack(fill="both", expand=True, pady=(0, 5))

        sy = ttk.Scrollbar(tree_frame, orient="vertical")
        sy.pack(side="right", fill="y")
        sx = ttk.Scrollbar(tree_frame, orient="horizontal")
        sx.pack(side="bottom", fill="x")

        self.remote_targets_list = ttk.Treeview(
            tree_frame, columns=("computer", "manager"), show="headings",
            selectmode="extended", height=20,
            yscrollcommand=sy.set, xscrollcommand=sx.set,
        )
        self.remote_targets_list.heading("computer", text="Компьютер")
        self.remote_targets_list.heading("manager", text="Менеджер")
        self.remote_targets_list.column("computer", width=150, minwidth=100)
        self.remote_targets_list.column("manager", width=200, minwidth=100)
        sy.config(command=self.remote_targets_list.yview)
        sx.config(command=self.remote_targets_list.xview)
        self.remote_targets_list.pack(side="left", fill="both", expand=True)
        self.targets_manager.register(self.remote_targets_list)

        btns = ttk.Frame(parent)
        btns.pack(fill="x")
        btns.columnconfigure(0, weight=1)
        btns.columnconfigure(1, weight=1)
        btns.columnconfigure(2, weight=1)
        ttk.Button(btns, text="Удалить", command=self.targets_manager.remove_selected).grid(row=0, column=0, sticky="ew", padx=(0, 2))
        ttk.Button(btns, text="Очистить", command=self.targets_manager.clear).grid(row=0, column=1, sticky="ew", padx=(2, 2))
        ttk.Button(btns, text="Экспорт", command=self.export_targets_shared).grid(row=0, column=2, sticky="ew", padx=(2, 0))

        add_frame = ttk.Frame(parent)
        add_frame.pack(fill="x", pady=(10, 0))
        self.remote_computer_entry = ttk.Entry(add_frame)
        self.remote_computer_entry.pack(fill="x", pady=(0, 5))
        self.remote_computer_entry.bind("<Return>", lambda e: self.add_manual_target(self.remote_computer_entry))

        add_btns = ttk.Frame(add_frame)
        add_btns.pack(fill="x")
        ttk.Button(add_btns, text="Добавить", command=lambda: self.add_manual_target(self.remote_computer_entry)).pack(side="left", fill="x", expand=True, padx=(0, 2))
        ttk.Button(add_btns, text="Импорт .txt", command=self.import_targets_shared).pack(side="left", fill="x", expand=True, padx=(2, 0))

    # ── Right column (AD) ────────────────────────────────────────────────

    def _setup_right_column(self, parent):
        ad_creds_frame = ttk.Frame(parent)
        ad_creds_frame.pack(fill="x", pady=(0, 5))

        grid_ad = ttk.Frame(ad_creds_frame)
        grid_ad.pack(fill="x")
        grid_ad.columnconfigure(1, weight=1)

        ttk.Label(grid_ad, text="Домен:").grid(row=0, column=0, sticky="w")
        self.remote_ad_domain_entry = ttk.Entry(grid_ad)
        self.remote_ad_domain_entry.grid(row=0, column=1, sticky="ew")
        self.remote_ad_domain_entry.insert(0, settings.ad_default_domain)

        ttk.Label(grid_ad, text="Пользователь:").grid(row=1, column=0, sticky="w")
        self.remote_ad_user_entry = ttk.Entry(grid_ad)
        self.remote_ad_user_entry.grid(row=1, column=1, sticky="ew")

        ttk.Label(grid_ad, text="Пароль:").grid(row=2, column=0, sticky="w")
        self.remote_ad_password_entry = ttk.Entry(grid_ad, show="*")
        self.remote_ad_password_entry.grid(row=2, column=1, sticky="ew")

        self.remote_ad_use_ntlm_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(ad_creds_frame, text="NTLM", variable=self.remote_ad_use_ntlm_var).pack(anchor="w")

        ttk.Label(parent, text="Base DN:").pack(anchor="w")
        dn_frame = ttk.Frame(parent)
        dn_frame.pack(fill="x", pady=(0, 5))
        self.remote_ad_base_dn_entry = ttk.Entry(dn_frame)
        self.remote_ad_base_dn_entry.pack(side="left", fill="x", expand=True)
        self.remote_ad_base_dn_entry.insert(0, settings.ad_default_base_dn)
        ttk.Button(dn_frame, text="...", width=3, command=self._remote_open_ad_path_picker).pack(side="left")

        ad_btn_frame = ttk.Frame(parent)
        ad_btn_frame.pack(fill="x")
        self.remote_ad_load_btn = ttk.Button(ad_btn_frame, text="Загрузить из AD", command=self.remote_load_ad_computers)
        self.remote_ad_load_btn.pack(side="left", fill="x", expand=True, padx=(0, 2))
        ttk.Button(ad_btn_frame, text="Добавить", command=self.add_selected_ad_shared).pack(side="left", fill="x", expand=True, padx=(2, 0))

        ttk.Label(parent, text="Результаты поиска:").pack(anchor="w", pady=(10, 0))

        ad_tree_frame = ttk.Frame(parent)
        ad_tree_frame.pack(fill="both", expand=True)
        sy = ttk.Scrollbar(ad_tree_frame, orient="vertical")
        sy.pack(side="right", fill="y")
        sx = ttk.Scrollbar(ad_tree_frame, orient="horizontal")
        sx.pack(side="bottom", fill="x")

        self.remote_ad_available_list = ttk.Treeview(
            ad_tree_frame, columns=("computer", "manager"), show="headings",
            selectmode="extended", height=20,
            yscrollcommand=sy.set, xscrollcommand=sx.set,
        )
        self.remote_ad_available_list.heading("computer", text="Компьютер")
        self.remote_ad_available_list.heading("manager", text="Менеджер")
        self.remote_ad_available_list.column("computer", width=150, minwidth=100)
        self.remote_ad_available_list.column("manager", width=200, minwidth=100)
        sy.config(command=self.remote_ad_available_list.yview)
        sx.config(command=self.remote_ad_available_list.xview)
        self.remote_ad_available_list.pack(side="left", fill="both", expand=True)
        self.ad_manager.register(self.remote_ad_available_list)

    # ── UI helpers ───────────────────────────────────────────────────────

    def _update_remote_mode_ui(self):
        multi = bool(self.remote_multi_var.get())
        self.remote_command_entry.configure(state="disabled" if multi else "normal")
        self.remote_args_entry.configure(state="disabled" if multi else "normal")
        self.remote_multi_area.configure(state="normal" if multi else "disabled")

    def _browse_remote_file(self):
        path = filedialog.askopenfilename(title="Выберите файл для запуска", filetypes=[("All files", "*.*")])
        if path:
            self.remote_file_entry.delete(0, tk.END)
            self.remote_file_entry.insert(0, path)

    def _browse_remote_script(self):
        path = filedialog.askopenfilename(
            title="Выберите скрипт для запуска",
            filetypes=[
                ("Script files", "*.vbs;*.cmd;*.bat;*.ps1"),
                ("VBScript files", "*.vbs"),
                ("Batch files", "*.cmd;*.bat"),
                ("PowerShell files", "*.ps1"),
                ("All files", "*.*"),
            ],
        )
        if path:
            self.remote_script_entry.delete(0, tk.END)
            self.remote_script_entry.insert(0, path)

    def _apply_remote_preset(self):
        name = self.remote_preset_var.get().strip()
        preset = self.remote_presets.get(name) if name else None
        if not preset:
            return
        command, args, admin, detach, interactive = preset
        self.remote_command_entry.delete(0, tk.END)
        self.remote_command_entry.insert(0, command)
        self.remote_args_entry.delete(0, tk.END)
        self.remote_args_entry.insert(0, args)
        self.remote_admin_var.set(bool(admin))
        self.remote_detach_var.set(bool(detach))
        self.remote_interactive_var.set(bool(interactive))

    def _run_remote_preset(self):
        self._apply_remote_preset()
        self.run_remote_execute()

    def _remote_open_ad_path_picker(self):
        ADPathPicker(
            self.root,
            self.remote_ad_domain_entry.get().strip(),
            self.remote_ad_user_entry.get().strip(),
            self.remote_ad_password_entry.get(),
            self.remote_ad_base_dn_entry.get().strip(),
            bool(self.remote_ad_use_ntlm_var.get()),
            lambda dn: (self.remote_ad_base_dn_entry.delete(0, tk.END), self.remote_ad_base_dn_entry.insert(0, dn)),
        ).show()
