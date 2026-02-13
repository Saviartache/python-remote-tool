"""Main GUI application window."""

import os
import tkinter as tk
from tkinter import ttk, messagebox

from src.config.constants import APP_GEOMETRY, APP_TITLE, TAB_NAMES_LOCKED, TAB_NAMES_UNLOCKED
from src.config.settings import settings
from src.domain.file_deployer import FileDeployer
from src.domain.qbs_processor import QbsProcessor
from src.domain.remote_executor import RemoteExecutor
from src.infrastructure.file_system import FileSystemService
from src.interfaces.gui.components.logger import GUILogger
from src.interfaces.gui.components.shared_managers import SharedTreeviewManager
from src.interfaces.gui.tabs.file_deploy import FileDeployTab
from src.interfaces.gui.tabs.file_editor import FileEditorTab
from src.interfaces.gui.tabs.mass_processing import MassProcessingTab
from src.interfaces.gui.tabs.remote_run import RemoteRunTab
from src.interfaces.gui.theme import CrystalVioletTheme


class QbsGUI:
    """Top-level application window with authorisation gate."""

    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title(APP_TITLE)
        self.root.geometry(APP_GEOMETRY)

        CrystalVioletTheme.apply_theme(self.root)

        self.logger = GUILogger(self.root)

        # Infrastructure
        file_system = FileSystemService()

        # Domain services (injected via constructor)
        self.processor = QbsProcessor(file_system=file_system, logger=self.logger)
        self.deployer = FileDeployer(logger=self.logger)
        self.remote_executor = RemoteExecutor(logger=self.logger)

        # Shared state
        self.targets_manager = SharedTreeviewManager()
        self.ad_manager = SharedTreeviewManager()

        # Tab lock state
        self.tabs_unlocked = False
        self.locked_tabs: list = []
        self.main_tab_index: int = 0

        self._setup_ui()

    # ── UI Setup ─────────────────────────────────────────────────────────

    def _setup_ui(self) -> None:
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_selected)

        self._create_main_tab()
        self._create_locked_tabs()
        self.notebook.select(0)

    def _create_main_tab(self) -> None:
        main_frame = ttk.Frame(self.notebook)
        self.notebook.add(main_frame, text="[MAIN] Главная")
        self.main_tab_index = 0

        container = ttk.Frame(main_frame)
        container.place(relx=0.5, rely=0.5, anchor="center")

        ttk.Label(container, text="Добро пожаловать!", font=("Arial", 24, "bold")).pack(pady=20)
        ttk.Label(
            container,
            text="Для доступа к функциям приложения\nнеобходима авторизация",
            font=("Arial", 12), justify="center",
        ).pack(pady=10)
        ttk.Button(
            container, text="Проверить доступ",
            command=self._check_authorization, width=30,
        ).pack(pady=20)
        ttk.Label(
            container,
            text="Все вкладки заблокированы [LOCKED]",
            font=("Arial", 10), foreground="gray",
        ).pack(pady=10)

    def _create_locked_tabs(self) -> None:
        self.tab_configs = [
            {
                "name": TAB_NAMES_LOCKED[0],
                "creator": lambda: MassProcessingTab(
                    self.notebook, self.processor, self.logger, self.root,
                ),
            },
            {
                "name": TAB_NAMES_LOCKED[1],
                "creator": lambda: FileEditorTab(
                    self.notebook, self.processor, self.logger, self.root,
                ),
            },
            {
                "name": TAB_NAMES_LOCKED[2],
                "creator": lambda: FileDeployTab(
                    self.notebook, self.deployer, self.remote_executor,
                    self.logger, self.root,
                    self.targets_manager, self.ad_manager,
                ),
            },
            {
                "name": TAB_NAMES_LOCKED[3],
                "creator": lambda: RemoteRunTab(
                    self.notebook, self.remote_executor, self.deployer,
                    self.logger, self.root,
                    self.targets_manager, self.ad_manager,
                ),
            },
        ]

        for i, cfg in enumerate(self.tab_configs):
            frame = self._locked_placeholder()
            self.notebook.add(frame, text=cfg["name"])
            self.locked_tabs.append(i + 1)

    def _locked_placeholder(self) -> ttk.Frame:
        frame = ttk.Frame(self.notebook)
        container = ttk.Frame(frame)
        container.place(relx=0.5, rely=0.5, anchor="center")

        ttk.Label(container, text="[LOCKED]", font=("Arial", 48, "bold")).pack(pady=20)
        ttk.Label(container, text="Эта вкладка заблокирована", font=("Arial", 14, "bold")).pack(pady=10)
        ttk.Label(container, text="Требуется проверка доступа", font=("Arial", 10), foreground="gray").pack(pady=5)
        ttk.Button(container, text="Проверить доступ", command=self._check_authorization, width=20).pack(pady=15)
        return frame

    # ── Auth ─────────────────────────────────────────────────────────────

    def _on_tab_selected(self, event) -> None:
        if self.tabs_unlocked:
            return
        idx = self.notebook.index(self.notebook.select())
        if idx != self.main_tab_index and idx in self.locked_tabs:
            self.root.after(10, lambda: self.notebook.select(self.main_tab_index))
            self._check_authorization()

    def _check_authorization(self) -> None:
        try:
            current_user = os.getlogin()
        except Exception:
            current_user = os.environ.get("USERNAME", "Unknown")
        if not current_user:
            current_user = os.environ.get("USERNAME", "Unknown")

        if current_user in settings.allowed_users:
            self._unlock_all_tabs()
        else:
            messagebox.showerror(
                "Ошибка доступа",
                f"Пользователю {current_user} доступ запрещен!",
                parent=self.root,
            )

    def _unlock_all_tabs(self) -> None:
        self.tabs_unlocked = True
        self.notebook.forget(self.main_tab_index)
        for tab_id in self.notebook.tabs():
            self.notebook.forget(tab_id)

        for i, cfg in enumerate(self.tab_configs):
            cfg["creator"]()
            tab_index = self.notebook.index("end") - 1
            self.notebook.tab(tab_index, text=TAB_NAMES_UNLOCKED[i])

        self.notebook.select(0)
        self.logger.log("[OK] Все вкладки разблокированы", "info")

    # ── Run ──────────────────────────────────────────────────────────────

    def run(self) -> None:
        for widget in self.root.pack_slaves():
            widget.pack_forget()

        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)
        self.logger.frame.pack(fill="both", expand=False, padx=10, pady=5)
        self.root.mainloop()
