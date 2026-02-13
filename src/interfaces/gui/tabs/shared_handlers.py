"""Shared handler mixins extracted from deploy and remote-run tabs.

Eliminates code duplication for target management, network checks,
and command wrapping across multiple tab implementations.
"""

import csv
import shlex
import subprocess
import tkinter as tk
from pathlib import Path, PureWindowsPath
from tkinter import filedialog, messagebox
from typing import List, Tuple


class TargetManagementMixin:
    """Common handlers for target-computer list management."""

    def add_manual_target(self, entry: tk.Entry) -> None:
        value = entry.get().strip()
        if not value:
            return
        self.targets_manager.append([value])
        entry.delete(0, tk.END)

    def import_targets_shared(self) -> None:
        file_path = filedialog.askopenfilename(
            title="Импорт списка компьютеров",
            filetypes=[
                ("CSV files", "*.csv"),
                ("Text files", "*.txt"),
                ("All files", "*.*"),
            ],
        )
        if not file_path:
            return
        try:
            items: list = []
            file_ext = Path(file_path).suffix.lower()

            with open(file_path, "r", encoding="utf-8") as f:
                if file_ext == ".csv":
                    reader = csv.reader(f)
                    first_row = next(reader, None)
                    if first_row and first_row[0].lower() in [
                        "компьютер", "computer", "имя", "name",
                    ]:
                        pass  # header row, skip
                    elif first_row:
                        if len(first_row) >= 2:
                            items.append({"name": first_row[0].strip(), "manager": first_row[1].strip()})
                        elif first_row[0].strip():
                            items.append({"name": first_row[0].strip(), "manager": ""})

                    for row in reader:
                        if row:
                            if len(row) >= 2:
                                items.append({"name": row[0].strip(), "manager": row[1].strip()})
                            elif row[0].strip():
                                items.append({"name": row[0].strip(), "manager": ""})
                else:
                    for line in f:
                        name = line.strip()
                        if name:
                            items.append({"name": name, "manager": ""})

            if items:
                self.targets_manager.append(items)
                self.logger.log(f"Импортировано: {len(items)} компьютеров", "green")
            else:
                self.logger.log("Файл пуст или неверный формат", "orange")
        except Exception as e:
            self.logger.log(f"Ошибка импорта: {e}", "red")
            messagebox.showerror("Ошибка импорта", str(e))

    def export_targets_shared(self) -> None:
        items = self.targets_manager.get_all_items()
        if not items:
            messagebox.showwarning("Экспорт", "Список компьютеров пуст")
            return

        file_path = filedialog.asksaveasfilename(
            title="Сохранить список компьютеров",
            defaultextension=".csv",
            filetypes=[
                ("CSV files", "*.csv"),
                ("Text files", "*.txt"),
                ("All files", "*.*"),
            ],
        )
        if not file_path:
            return

        try:
            file_ext = Path(file_path).suffix.lower()
            with open(file_path, "w", encoding="utf-8", newline="") as f:
                if file_ext == ".csv":
                    writer = csv.writer(f)
                    writer.writerow(["Компьютер", "Менеджер"])
                    for item in items:
                        writer.writerow([item.get("name", ""), item.get("manager", "")])
                else:
                    for item in items:
                        f.write(item.get("name", "") + "\n")

            self.logger.log(f"Список сохранен: {file_path} ({len(items)} компьютеров)", "green")
            messagebox.showinfo("Экспорт", f"Список компьютеров сохранен ({len(items)} шт.)")
        except Exception as e:
            self.logger.log(f"Ошибка экспорта: {e}", "red")
            messagebox.showerror("Ошибка экспорта", str(e))


class NetworkCheckMixin:
    """Common network-availability helpers."""

    @staticmethod
    def _ping_host(host: str, timeout_ms: int = 1000) -> bool:
        try:
            result = subprocess.run(
                ["ping", "-n", "1", "-w", str(timeout_ms), host],
                capture_output=True, text=True, check=False,
            )
            return result.returncode == 0
        except Exception:
            return False

    def _filter_online_hosts(
        self, computers: list, *, check_ping: bool, skip_offline: bool,
    ) -> list:
        if not check_ping:
            return computers
        online = []
        for host in computers:
            if self._ping_host(host):
                online.append(host)
            else:
                self.logger.log(f"ПК недоступен (ping): {host}", "orange")
        if not online and skip_offline:
            self.logger.log("Все ПК недоступны по ping", "orange")
        return online


class CommandHelpersMixin:
    """Command wrapping utilities for remote execution."""

    @staticmethod
    def _ensure_absolute_windows_path(value: str) -> bool:
        if not value:
            return False
        if value.startswith("\\\\"):
            return True
        return PureWindowsPath(value).is_absolute()

    @staticmethod
    def _wrap_command_for_script(path_str: str, args_str: str) -> Tuple[str, list]:
        suffix = Path(path_str).suffix.lower()
        user_args = shlex.split(args_str, posix=False) if args_str else []

        if suffix in [".bat", ".cmd"]:
            return "cmd.exe", ["/c", path_str] + user_args
        if suffix == ".vbs":
            return "wscript.exe", [path_str] + user_args
        if suffix == ".ps1":
            return "powershell.exe", [
                "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", path_str,
            ] + user_args
        return path_str, user_args
