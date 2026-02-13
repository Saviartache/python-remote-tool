"""Remote run tab — event handlers."""

import shlex
import threading
import time
import tkinter as tk
from pathlib import Path, PureWindowsPath
from tkinter import messagebox

from src.config.constants import REMOTE_PRESETS, REMOTE_SCRIPTS_DIR
from src.infrastructure.ad_service import ActiveDirectoryService
from src.interfaces.gui.tabs.shared_handlers import (
    CommandHelpersMixin,
    NetworkCheckMixin,
    TargetManagementMixin,
)


class RemoteRunHandlersMixin(TargetManagementMixin, NetworkCheckMixin, CommandHelpersMixin):
    """Handles all actions on the remote-run tab."""

    @staticmethod
    def _build_remote_presets():
        return REMOTE_PRESETS

    def stop_remote_execution(self):
        self.remote_stop_event.set()
        self.logger.log("Остановка: запрос на прерывание отправлен", "orange")

    # ── Common option gathering ──────────────────────────────────────────

    def _gather_exec_options(self):
        return {
            "run_as_admin": bool(self.remote_admin_var.get()),
            "elevated": bool(self.remote_elevated_var.get()),
            "interactive": bool(self.remote_interactive_var.get()),
            "detach": bool(self.remote_detach_var.get()),
            "prefer_64": self.remote_psexec_choice_var.get() != "psexec",
            "psexec_choice": self.remote_psexec_choice_var.get(),
            "ad_user": self.remote_ad_user_entry.get().strip(),
            "ad_password": self.remote_ad_password_entry.get(),
            "working_dir": self.remote_workdir_entry.get().strip(),
            "return_output": bool(self.remote_return_output_var.get()),
            "session_id": (
                int(v) if (v := self.remote_session_id_entry.get().strip()).isdigit() else None
            ),
            "timeout_seconds": (
                int(v) if (v := self.remote_timeout_entry.get().strip()).isdigit() else None
            ),
        }

    def _apply_output_detach_fix(self, opts: dict) -> dict:
        if opts["return_output"] and opts["detach"]:
            self.logger.log("Отключен режим Detach (-d) для получения результата", "orange")
            opts["detach"] = False
        return opts

    def _log_interactive_warning(self, opts: dict):
        if opts["interactive"] and opts["ad_user"]:
            sid = opts["session_id"]
            info = f"Session {sid}" if sid is not None else "Session (Auto)"
            self.logger.log(
                f"ВНИМАНИЕ: Окна будут видны только если пользователь '{opts['ad_user']}' залогинен в {info}",
                "orange",
            )

    def _build_flags_str(self, opts: dict) -> str:
        flags = []
        if opts["run_as_admin"]:
            flags.append("admin")
        if opts["elevated"]:
            flags.append("elevated")
        if opts["interactive"]:
            flags.append("interactive")
        if opts["detach"]:
            flags.append("detach")
        if opts["return_output"]:
            flags.append("вернуть результат")
        flags.append(f"psexec={opts['psexec_choice']}")
        return ", ".join(flags)

    # ── Remote Script ────────────────────────────────────────────────────

    def run_remote_script(self):
        try:
            script_path = self.remote_script_entry.get().strip()
            if not script_path:
                messagebox.showerror("Ошибка", "Не выбран скрипт")
                return
            if not Path(script_path).is_file():
                messagebox.showerror("Ошибка", f"Файл не найден: {script_path}")
                return

            script_args = self.remote_script_args_entry.get().strip()
            global_args = self.remote_args_entry.get().strip()
            if not script_args and global_args:
                self.logger.log(
                    "ВНИМАНИЕ: Аргументы из верхней секции игнорируются. Введите их в поле 'Параметры скрипта'.",
                    "orange",
                )

            opts = self._apply_output_detach_fix(self._gather_exec_options())
            self._log_interactive_warning(opts)

            computers = self.targets_manager.get_computer_names()
            if not computers:
                messagebox.showerror("Ошибка", "Список компьютеров пуст")
                return
        except Exception as e:
            import traceback
            self.logger.log(f"Ошибка при подготовке запуска: {e}", "red")
            self.logger.log(f"Traceback:\n{traceback.format_exc()}", "grey")
            messagebox.showerror("Ошибка", f"Ошибка при подготовке: {e}")
            return

        self.remote_stop_event = threading.Event()
        self.remote_script_run_btn.configure(state="disabled")
        self.remote_stop_btn.configure(state="normal")
        progress_stop = self.progress.start("Запуск скрипта...")

        def task():
            try:
                filtered = self._filter_online_hosts(
                    computers,
                    check_ping=bool(self.remote_ping_var.get()),
                    skip_offline=bool(self.remote_skip_offline_var.get()),
                )
                if not filtered and self.remote_skip_offline_var.get():
                    raise ValueError("Нет доступных ПК для запуска")
                target_list = filtered if filtered else computers

                self.logger.log(
                    f"[СТАРТ] Запуск скрипта на ПК: {', '.join(target_list)} ({self._build_flags_str(opts)})",
                    "blue",
                )

                dest_dir = REMOTE_SCRIPTS_DIR
                script_name = Path(script_path).name
                self.logger.log(f"Копирование скрипта {script_name} -> {dest_dir}", "blue")
                copied = self.deployer.deploy_file(script_path, target_list, dest_dir, replace_local_user=False)
                if copied == 0:
                    raise ValueError("Не удалось скопировать файл ни на один ПК")

                time.sleep(0.5)
                remote_script_path = f"{dest_dir}\\{script_name}"
                self.logger.log(f"Запуск: {remote_script_path} {script_args}".strip(), "grey")

                command, command_args = self._wrap_command_for_script(remote_script_path, script_args)
                total_ok = self.remote_executor.execute(
                    target_list, command,
                    args=command_args or None,
                    run_as_admin=opts["run_as_admin"], detach=opts["detach"],
                    prefer_64=opts["prefer_64"], psexec_choice=opts["psexec_choice"],
                    stop_event=self.remote_stop_event,
                    username=opts["ad_user"] or None, password=opts["ad_password"] or None,
                    working_dir=opts["working_dir"] or None,
                    interactive=opts["interactive"], elevated=opts["elevated"],
                    timeout_seconds=opts["timeout_seconds"], session_id=opts["session_id"],
                    return_output=opts["return_output"],
                )

                self.logger.log(f"Скрипт оставлен в {remote_script_path} на удаленном ПК", "grey")
                self.root.after(0, lambda: messagebox.showinfo("Успех", f"Скрипт запущен на {total_ok} ПК"))
            except Exception as e:
                import traceback
                self.logger.log(f"Ошибка: {e}", "red")
                self.logger.log(f"Traceback:\n{traceback.format_exc()}", "grey")
                self.root.after(0, lambda err=str(e): messagebox.showerror("Ошибка", err))
            finally:
                progress_stop.set()
                self.root.after(0, lambda: self.remote_script_run_btn.configure(state="normal"))
                self.root.after(0, lambda: self.remote_stop_btn.configure(state="disabled"))

        threading.Thread(target=task, daemon=True).start()

    # ── Remote File ──────────────────────────────────────────────────────

    def run_remote_file(self):
        file_path = self.remote_file_entry.get().strip()
        args = self.remote_args_entry.get().strip()
        copy_before = bool(self.remote_copy_before_var.get())

        opts = self._apply_output_detach_fix(self._gather_exec_options())
        self._log_interactive_warning(opts)

        computers = self.targets_manager.get_computer_names()
        if not computers:
            messagebox.showerror("Ошибка", "Список компьютеров пуст")
            return

        self.remote_stop_event = threading.Event()
        self.remote_run_btn.configure(state="disabled")
        self.remote_stop_btn.configure(state="normal")
        progress_stop = self.progress.start("Удаленный запуск файла...")

        def task():
            try:
                filtered = self._filter_online_hosts(
                    computers,
                    check_ping=bool(self.remote_ping_var.get()),
                    skip_offline=bool(self.remote_skip_offline_var.get()),
                )
                if not filtered and self.remote_skip_offline_var.get():
                    raise ValueError("Нет доступных ПК для запуска")
                target_list = filtered if filtered else computers

                self.logger.log(
                    f"[СТАРТ] Запуск файла на ПК: {', '.join(target_list)} ({self._build_flags_str(opts)})",
                    "blue",
                )

                command_path = file_path
                if copy_before:
                    dest_dir = self.remote_copy_dest_entry.get().strip()
                    self.logger.log(f"Копирование файла: {file_path} -> {dest_dir}", "blue")
                    if file_path:
                        self.deployer.deploy_file(file_path, target_list, dest_dir, replace_local_user=False)
                        time.sleep(0.5)
                        command_path = str(PureWindowsPath(dest_dir) / Path(file_path).name)

                self.logger.log(f"Команда запуска: {command_path} {args}".strip(), "grey")
                command, command_args = self._wrap_command_for_script(command_path, args)
                total_ok = self.remote_executor.execute(
                    target_list, command,
                    args=command_args or None,
                    run_as_admin=opts["run_as_admin"], detach=opts["detach"],
                    prefer_64=opts["prefer_64"], psexec_choice=opts["psexec_choice"],
                    stop_event=self.remote_stop_event,
                    username=opts["ad_user"] or None, password=opts["ad_password"] or None,
                    working_dir=opts["working_dir"] or None,
                    interactive=opts["interactive"], elevated=opts["elevated"],
                    timeout_seconds=opts["timeout_seconds"], session_id=opts["session_id"],
                    return_output=opts["return_output"],
                )

                if copy_before:
                    self.logger.log(f"Файл оставлен на удаленном ПК: {command_path}", "grey")
                self.root.after(0, lambda: messagebox.showinfo("Успех", f"Запусков выполнено: {total_ok}"))
            except Exception as e:
                self.logger.log(f"Ошибка: {e}", "red")
                self.root.after(0, lambda err=str(e): messagebox.showerror("Ошибка", err))
            finally:
                progress_stop.set()
                self.root.after(0, lambda: self.remote_run_btn.configure(state="normal"))
                self.root.after(0, lambda: self.remote_stop_btn.configure(state="disabled"))

        threading.Thread(target=task, daemon=True).start()

    # ── Remote Execute ───────────────────────────────────────────────────

    def run_remote_execute(self):
        command = self.remote_command_entry.get().strip()
        args = self.remote_args_entry.get().strip()
        use_multi = bool(self.remote_multi_var.get())

        opts = self._apply_output_detach_fix(self._gather_exec_options())
        self._log_interactive_warning(opts)

        computers = self.targets_manager.get_computer_names()
        if not computers:
            messagebox.showerror("Ошибка", "Список компьютеров пуст")
            return

        self.remote_stop_event = threading.Event()
        self.remote_run_btn.configure(state="disabled")
        self.remote_stop_btn.configure(state="normal")
        progress_stop = self.progress.start("Удаленный запуск...")

        def task():
            try:
                filtered = self._filter_online_hosts(
                    computers,
                    check_ping=bool(self.remote_ping_var.get()),
                    skip_offline=bool(self.remote_skip_offline_var.get()),
                )
                if not filtered and self.remote_skip_offline_var.get():
                    raise ValueError("Нет доступных ПК для запуска")

                target_list = filtered if filtered else computers
                flags_str = self._build_flags_str(opts)

                if use_multi:
                    raw = self.remote_multi_area.get("1.0", tk.END)
                    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
                    host_commands = []
                    for host in target_list:
                        for line in lines:
                            parts = shlex.split(line, posix=False)
                            if parts:
                                self.logger.log(f"[{host}] Команда: {' '.join(parts)}", "grey")
                                host_commands.append((host, parts))

                    self.logger.log(
                        f"[СТАРТ] Запуск набора команд на ПК: {', '.join(target_list)} ({flags_str})",
                        "blue",
                    )
                    total_ok = self.remote_executor.execute_commands(
                        host_commands,
                        run_as_admin=opts["run_as_admin"], detach=opts["detach"],
                        prefer_64=opts["prefer_64"], psexec_choice=opts["psexec_choice"],
                        stop_event=self.remote_stop_event,
                        username=opts["ad_user"] or None, password=opts["ad_password"] or None,
                        working_dir=opts["working_dir"] or None,
                        interactive=opts["interactive"], elevated=opts["elevated"],
                        timeout_seconds=opts["timeout_seconds"], session_id=opts["session_id"],
                        return_output=opts["return_output"],
                    )
                else:
                    self.logger.log(
                        f"[СТАРТ] Запуск команды на ПК: {', '.join(target_list)} ({flags_str})",
                        "blue",
                    )
                    self.logger.log(f"Команда: {command} {args}".strip(), "grey")
                    total_ok = self.remote_executor.execute(
                        target_list, command,
                        args=args or None,
                        run_as_admin=opts["run_as_admin"], detach=opts["detach"],
                        prefer_64=opts["prefer_64"], psexec_choice=opts["psexec_choice"],
                        stop_event=self.remote_stop_event,
                        username=opts["ad_user"] or None, password=opts["ad_password"] or None,
                        working_dir=opts["working_dir"] or None,
                        interactive=opts["interactive"], elevated=opts["elevated"],
                        timeout_seconds=opts["timeout_seconds"], session_id=opts["session_id"],
                        return_output=opts["return_output"],
                    )

                self.root.after(0, lambda: messagebox.showinfo("Успех", f"Команд выполнено успешно: {total_ok}"))
            except Exception as e:
                self.logger.log(f"Ошибка: {e}", "red")
                self.root.after(0, lambda err=str(e): messagebox.showerror("Ошибка", err))
            finally:
                progress_stop.set()
                self.root.after(0, lambda: self.remote_run_btn.configure(state="normal"))
                self.root.after(0, lambda: self.remote_stop_btn.configure(state="disabled"))

        threading.Thread(target=task, daemon=True).start()

    # ── AD ───────────────────────────────────────────────────────────────

    def remote_load_ad_computers(self):
        self.remote_ad_load_btn.configure(state="disabled")
        progress_stop = self.progress.start("AD: поиск...")

        def task():
            try:
                domain = self.remote_ad_domain_entry.get().strip()
                username = self.remote_ad_user_entry.get().strip()
                password = self.remote_ad_password_entry.get()
                base_dn = self.remote_ad_base_dn_entry.get().strip()
                use_ntlm = bool(self.remote_ad_use_ntlm_var.get())

                if (username or password) and not (username and password):
                    raise ValueError("Для AD-логина укажите и пользователя, и пароль")

                ad_service = ActiveDirectoryService()
                computers = ad_service.fetch_workstations(
                    username=username or None,
                    password=password or None,
                    domain=domain or None,
                    base_dn=base_dn or None,
                    use_ntlm=use_ntlm,
                    logger=self.logger,
                )
                self.root.after(0, lambda: self.ad_manager.set_items(computers))
            except Exception as e:
                self.logger.log(f"Ошибка AD: {e}", "red")
                self.root.after(0, lambda err=str(e): messagebox.showerror("Ошибка AD", err))
            finally:
                progress_stop.set()
                self.root.after(0, lambda: self.remote_ad_load_btn.configure(state="normal"))

        threading.Thread(target=task, daemon=True).start()

    def add_selected_ad_shared(self):
        items = self.ad_manager.get_selected_items_from_any()
        if items:
            self.targets_manager.append(items)
