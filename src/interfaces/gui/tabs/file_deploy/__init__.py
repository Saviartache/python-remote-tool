"""File deployment tab (copy / install modes)."""

from tkinter import ttk

from src.interfaces.gui.components.progress import LiveProgress
from src.interfaces.gui.tabs.file_deploy.handlers import FileDeployHandlersMixin
from src.interfaces.gui.tabs.file_deploy.interface import FileDeployInterfaceMixin


class FileDeployTab(FileDeployInterfaceMixin, FileDeployHandlersMixin):
    def __init__(self, notebook, deployer, remote_executor, logger, root, targets_manager, ad_manager):
        self.deployer = deployer
        self.remote_executor = remote_executor
        self.logger = logger
        self.root = root
        self.targets_manager = targets_manager
        self.ad_manager = ad_manager

        self.progress = LiveProgress(logger, root)

        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="Рассылка файла")
        self.setup_ui()
