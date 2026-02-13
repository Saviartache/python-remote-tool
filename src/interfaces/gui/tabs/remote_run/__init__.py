"""Remote execution tab."""

import threading
from tkinter import ttk

from src.interfaces.gui.components.progress import LiveProgress
from src.interfaces.gui.tabs.remote_run.handlers import RemoteRunHandlersMixin
from src.interfaces.gui.tabs.remote_run.interface import RemoteRunInterfaceMixin


class RemoteRunTab(RemoteRunInterfaceMixin, RemoteRunHandlersMixin):
    def __init__(self, notebook, remote_executor, deployer, logger, root, targets_manager, ad_manager):
        self.remote_executor = remote_executor
        self.deployer = deployer
        self.logger = logger
        self.root = root
        self.targets_manager = targets_manager
        self.ad_manager = ad_manager

        self.progress = LiveProgress(logger, root)
        self.remote_stop_event = threading.Event()
        self.remote_presets = self._build_remote_presets()

        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="Удаленный запуск")
        self.setup_ui()
