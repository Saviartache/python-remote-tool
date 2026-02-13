"""Single QBS file editor tab."""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
from pathlib import Path

from src.infrastructure.file_system import FileSystemService
from src.infrastructure.path_resolver import PathResolverService


class FileEditorTab:
    def __init__(self, notebook, processor, logger, root):
        self.processor = processor
        self.logger = logger
        self.root = root
        self._path_resolver = PathResolverService()
        self._fs = FileSystemService()

        self.current_file_path = None
        self.current_file_data = None
        self.file_options: list = []

        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="Редактор файла")
        self._setup_ui()

    def _setup_ui(self):
        container = ttk.Frame(self.frame, padding=10)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)
        container.columnconfigure(1, weight=2)
        container.rowconfigure(0, weight=1)

        select_frame = ttk.LabelFrame(container, text="Выбор файла", padding=5)
        select_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        ttk.Label(select_frame, text="ЛИБО Путь к папке (точечно):").grid(row=0, column=0, sticky="w")
        self.editor_folder_entry = ttk.Entry(select_frame)
        self.editor_folder_entry.grid(row=1, column=0, sticky="ew", padx=(0, 5))
        self.editor_folder_entry.bind("<KeyRelease>", lambda e: self._refresh_file_list())

        ttk.Label(select_frame, text="ЛИБО Имя компьютера:").grid(row=0, column=1, sticky="w")
        self.editor_computer_entry = ttk.Entry(select_frame)
        self.editor_computer_entry.grid(row=1, column=1, sticky="ew", padx=(5, 0))
        self.editor_computer_entry.bind("<KeyRelease>", lambda e: self._refresh_file_list())

        select_frame.columnconfigure(0, weight=1)
        select_frame.columnconfigure(1, weight=1)

        ttk.Label(select_frame, text="Выберите файл:").grid(row=2, column=0, columnspan=2, sticky="w", pady=(5, 0))
        self.file_list_var = tk.StringVar()
        self.file_combobox = ttk.Combobox(select_frame, textvariable=self.file_list_var, state="readonly")
        self.file_combobox.grid(row=3, column=0, columnspan=2, sticky="ew")
        self.file_combobox.bind("<<ComboboxSelected>>", self._on_file_selected)

        editor_area = ttk.LabelFrame(container, text="Редактирование", padding=5)
        editor_area.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        self.file_label = ttk.Label(editor_area, text="Файл не выбран", font=("", 10, "bold"))
        self.file_label.pack(anchor="w", pady=(0, 5))

        ttk.Label(editor_area, text="QueryTemplateAddress:").pack(anchor="w")
        self.manual_qta_entry = ttk.Entry(editor_area)
        self.manual_qta_entry.pack(fill="x", pady=(0, 10))

        ttk.Label(editor_area, text="Условия (Conditions):").pack(anchor="w")

        self.tree = ttk.Treeview(
            editor_area, columns=("Column", "Operator", "Values"),
            show="headings", height=8,
        )
        self.tree.heading("Column", text="Колонка")
        self.tree.heading("Operator", text="Оператор")
        self.tree.heading("Values", text="Значения")
        self.tree.pack(fill="both", expand=True, pady=(0, 5))

        cond_edit_frame = ttk.Frame(editor_area)
        cond_edit_frame.pack(fill="x", pady=(0, 10))

        self.cond_values_entry = ttk.Entry(cond_edit_frame)
        self.cond_values_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))

        ttk.Button(
            cond_edit_frame, text="Обновить выбранное", command=self._update_condition,
        ).pack(side="right")

        ttk.Button(
            editor_area, text="Сохранить изменения", command=self._save_changes,
        ).pack(fill="x")

    # ── Handlers ─────────────────────────────────────────────────────────

    def _refresh_file_list(self):
        folder = self.editor_folder_entry.get()
        computer = self.editor_computer_entry.get()

        if not folder and not computer:
            self.file_combobox["values"] = []
            return

        def task():
            try:
                hostname = computer if computer else None
                target_folders = self._path_resolver.get_target_folders(
                    hostname, folder if folder else None,
                )

                options = []
                for tf in target_folders:
                    path = Path(tf)
                    if path.is_dir():
                        for f in path.iterdir():
                            if f.is_file() and f.suffix == ".conditions":
                                if computer:
                                    try:
                                        user_name = f.parts[2] if len(f.parts) > 2 else "Unknown"
                                        display_name = f"[{user_name}] {f.name}"
                                    except Exception:
                                        display_name = f.name
                                else:
                                    display_name = f.name
                                options.append((display_name, str(f)))

                options.sort(key=lambda x: x[0])
                self.file_options = options

                self.root.after(
                    0, lambda: self.file_combobox.configure(values=[o[0] for o in options]),
                )

                if options:
                    self.logger.log(f"Найдено файлов для редактирования: {len(options)}", "grey")
                else:
                    self.logger.log("Файлы .conditions не найдены", "orange")
            except Exception as e:
                self.logger.log(f"Ошибка при обновлении списка файлов: {e}", "red")

        threading.Thread(target=task, daemon=True).start()

    def _on_file_selected(self, event):
        idx = self.file_combobox.current()
        if idx >= 0:
            self._load_file(self.file_options[idx][1])

    def _load_file(self, path: str):
        try:
            self.current_file_path = path
            self.current_file_data = self._fs.read_json_bom(Path(path))
            self.file_label.config(text=f"Файл: {Path(path).name}")
            self.manual_qta_entry.delete(0, tk.END)
            self.manual_qta_entry.insert(0, self.current_file_data.get("QueryTemplateAddress", ""))

            for item in self.tree.get_children():
                self.tree.delete(item)

            for cond in self.current_file_data.get("Conditions", []):
                self.tree.insert("", "end", values=(
                    cond.get("ColumnName", ""),
                    cond.get("Operator", ""),
                    ", ".join(map(str, cond.get("Values", []))),
                ))
        except Exception as e:
            self.logger.log(f"Ошибка при загрузке файла: {e}", "red")

    def _update_condition(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Сначала выберите условие в таблице")
            return

        new_vals = [v.strip() for v in self.cond_values_entry.get().split(",") if v.strip()]
        item_idx = self.tree.index(selected[0])

        if self.current_file_data and "Conditions" in self.current_file_data:
            self.current_file_data["Conditions"][item_idx]["Values"] = new_vals
            current_values = list(self.tree.item(selected[0], "values"))
            current_values[2] = ", ".join(new_vals)
            self.tree.item(selected[0], values=current_values)
            self.logger.log("Условие обновлено в памяти", "green")

    def _save_changes(self):
        if not self.current_file_path or not self.current_file_data:
            messagebox.showerror("Ошибка", "Файл не открыт")
            return

        try:
            new_qta = self.manual_qta_entry.get()
            self.processor.update_single_file(
                self.current_file_path,
                new_qta=new_qta,
                conditions=self.current_file_data.get("Conditions"),
            )
            self.logger.log("Файл успешно сохранен!", "green")
            messagebox.showinfo("Успех", "Файл успешно сохранен!")
        except Exception as e:
            self.logger.log(f"Ошибка при сохранении: {e}", "red")
            messagebox.showerror("Ошибка", f"Ошибка при сохранении: {e}")
