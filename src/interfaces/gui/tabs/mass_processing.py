"""Mass QBS processing tab."""

import tkinter as tk
from tkinter import ttk, messagebox
import threading

from src.infrastructure.path_resolver import PathResolverService


class MassProcessingTab:
    def __init__(self, notebook, processor, logger, root):
        self.processor = processor
        self.logger = logger
        self.root = root
        self._path_resolver = PathResolverService()

        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="Массовая обработка")
        self._setup_ui()

    def _setup_ui(self):
        container = ttk.Frame(self.frame, padding=10)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)
        container.columnconfigure(1, weight=1)
        container.rowconfigure(0, weight=1)

        source_frame = ttk.LabelFrame(container, text="Источник", padding=5)
        source_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        params_frame = ttk.LabelFrame(container, text="Параметры", padding=5)
        params_frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        source_frame.columnconfigure(0, weight=1)
        ttk.Label(source_frame, text="Путь к папке (точечно):").grid(row=0, column=0, sticky="w")
        self.folder_path_entry = ttk.Entry(source_frame)
        self.folder_path_entry.grid(row=1, column=0, sticky="ew", pady=(0, 10))

        ttk.Label(source_frame, text="Имя компьютера (поиск по всем юзерам в 'Мои запросы'):").grid(
            row=2, column=0, sticky="w"
        )
        self.computer_name_entry = ttk.Entry(source_frame)
        self.computer_name_entry.grid(row=3, column=0, sticky="ew")

        params_frame.columnconfigure(0, weight=1)
        params_frame.columnconfigure(1, weight=1)

        ttk.Label(params_frame, text="Старый префикс (до _):").grid(row=0, column=0, sticky="w", padx=(0, 5))
        ttk.Label(params_frame, text="Новый префикс (до _):").grid(row=0, column=1, sticky="w", padx=(5, 0))
        self.old_prefix_entry = ttk.Entry(params_frame)
        self.old_prefix_entry.grid(row=1, column=0, sticky="ew", padx=(0, 5), pady=(0, 10))
        self.prefix_entry = ttk.Entry(params_frame)
        self.prefix_entry.grid(row=1, column=1, sticky="ew", padx=(5, 0), pady=(0, 10))

        ttk.Label(params_frame, text="Старый QueryTemplateAddress:").grid(row=2, column=0, sticky="w", padx=(0, 5))
        ttk.Label(params_frame, text="Новый QueryTemplateAddress:").grid(row=2, column=1, sticky="w", padx=(5, 0))
        self.old_qta_entry = ttk.Entry(params_frame)
        self.old_qta_entry.grid(row=3, column=0, sticky="ew", padx=(0, 5), pady=(0, 10))
        self.new_qta_entry = ttk.Entry(params_frame)
        self.new_qta_entry.grid(row=3, column=1, sticky="ew", padx=(5, 0), pady=(0, 10))

        self.delete_replaced_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            params_frame,
            text="Удалить заменяемые файлы, не оставлять дубликаты",
            variable=self.delete_replaced_var,
        ).grid(row=4, column=0, columnspan=2, sticky="w", pady=(0, 10))

        self.process_btn = ttk.Button(
            params_frame, text="Запустить массовую обработку",
            command=self._run_mass_processing,
        )
        self.process_btn.grid(row=5, column=0, columnspan=2, sticky="ew")

    def _run_mass_processing(self):
        folder = self.folder_path_entry.get()
        computer = self.computer_name_entry.get()
        old_prefix = self.old_prefix_entry.get()
        prefix = self.prefix_entry.get()
        old_qta = self.old_qta_entry.get()
        new_qta = self.new_qta_entry.get()
        delete_replaced = bool(self.delete_replaced_var.get())

        if not folder and not computer:
            messagebox.showerror("Ошибка", "Нужно указать либо путь к папке, либо имя компьютера")
            return

        self.process_btn.configure(state="disabled")

        def task():
            try:
                hostname = computer if computer else None
                target_folders = self._path_resolver.get_target_folders(
                    hostname, folder if folder else None,
                )

                if not target_folders:
                    self.logger.log("Целевые папки не найдены", "red")
                    return

                total_count = 0
                for target_folder in target_folders:
                    self.logger.log(f"Обработка: {target_folder}", "blue")
                    count = self.processor.process_mass(
                        target_folder, prefix, new_qta,
                        old_prefix=old_prefix, old_qta=old_qta,
                        delete_replaced_files=delete_replaced,
                    )
                    total_count += count

                self.logger.log(f"Успех! Всего обработано файлов: {total_count}", "green")
                self.root.after(
                    0, lambda: messagebox.showinfo("Успех", f"Обработка завершена! Файлов: {total_count}"),
                )
            except Exception as e:
                self.logger.log(f"Ошибка: {e}", "red")
                self.root.after(0, lambda err=str(e): messagebox.showerror("Ошибка", err))
            finally:
                self.root.after(0, lambda: self.process_btn.configure(state="normal"))

        threading.Thread(target=task, daemon=True).start()
