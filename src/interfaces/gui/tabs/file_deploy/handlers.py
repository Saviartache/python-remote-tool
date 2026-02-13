"""File deploy tab — event handlers."""

import threading
from pathlib import Path, PureWindowsPath
from tkinter import messagebox

from src.infrastructure.ad_service import ActiveDirectoryService
from src.interfaces.gui.tabs.shared_handlers import (
    CommandHelpersMixin,
    NetworkCheckMixin,
    TargetManagementMixin,
)


class FileDeployHandlersMixin(TargetManagementMixin, NetworkCheckMixin, CommandHelpersMixin):
    """Handles all actions on the file-deploy tab."""

    def load_ad_computers(self):
        self.ad_load_btn.configure(state="disabled")
        progress_stop = self.progress.start("AD: поиск...")

        def task():
            try:
                domain = self.ad_domain_entry.get().strip()
                username = self.ad_user_entry.get().strip()
                password = self.ad_password_entry.get()
                base_dn = self.ad_base_dn_entry.get().strip()
                use_ntlm = bool(self.ad_use_ntlm_var.get())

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
                self.root.after(0, lambda: self.ad_load_btn.configure(state="normal"))

        threading.Thread(target=task, daemon=True).start()

    def add_selected_ad_shared(self):
        items = self.ad_manager.get_selected_items_from_any()
        if items:
            self.targets_manager.append(items)

    def run_deploy(self):
        file_path = self.deploy_file_entry.get().strip()
        folder_path = self.deploy_folder_entry.get().strip()
        auto_install = bool(self.deploy_auto_install_var.get())
        auto_install_admin = bool(self.deploy_auto_install_admin_var.get())
        mode = self.deploy_mode_var.get()

        if mode == "copy":
            if not file_path and not folder_path:
                messagebox.showerror("Ошибка", "Укажите файл или папку для рассылки")
                return
            dest_choice = self.deploy_dest_var.get()
            custom_dest = self.deploy_custom_entry.get().strip()
            if dest_choice == "Рабочий стол (все пользователи)":
                destination = "desktop"
            elif dest_choice == "Диск C:\\":
                destination = "croot"
            else:
                destination = custom_dest

        self.deploy_btn.configure(state="disabled")
        progress_stop = self.progress.start("Копирование...")

        def task():
            try:
                computers = self.targets_manager.get_computer_names()
                if not computers:
                    raise ValueError("Список компьютеров пуст")

                if mode == "install":
                    if self.install_confirm_var.get():
                        if not messagebox.askyesno("Подтверждение", f"Запустить установку на ПК: {len(computers)}?"):
                            return
                    filtered = self._filter_online_hosts(
                        computers,
                        check_ping=bool(self.install_ping_var.get()),
                        skip_offline=bool(self.install_skip_offline_var.get()),
                    )
                    if not filtered and self.install_skip_offline_var.get():
                        raise ValueError("Нет доступных ПК для установки")
                    install_total = self._run_install_mode(
                        filtered if filtered else computers, file_path, folder_path,
                    )
                    self.root.after(
                        0, lambda: messagebox.showinfo("Успех", f"Установка завершена. Запусков: {install_total}"),
                    )
                else:
                    if folder_path:
                        total = self.deployer.deploy_folder(folder_path, computers, destination)
                    else:
                        total = self.deployer.deploy_file(
                            file_path, computers, destination,
                            replace_local_user=bool(self.deploy_local_user_var.get()),
                        )
                        if auto_install:
                            install_count = self._run_auto_install(
                                file_path, computers, destination, auto_install_admin,
                            )
                            self.logger.log(f"Автоустановка: выполнено запусков {install_count}", "grey")
                    self.root.after(0, lambda: messagebox.showinfo("Успех", f"Копирование завершено. Файлов: {total}"))
            except Exception as e:
                self.logger.log(f"Ошибка: {e}", "red")
                self.root.after(0, lambda err=str(e): messagebox.showerror("Ошибка", err))
            finally:
                progress_stop.set()
                self.root.after(0, lambda: self.deploy_btn.configure(state="normal"))

        threading.Thread(target=task, daemon=True).start()

    # ── Auto-install ─────────────────────────────────────────────────────

    def _run_auto_install(self, file_path, computers, destination, run_as_admin):
        source = Path(file_path)
        if source.suffix.lower() != ".exe":
            self.logger.log("Автоустановка доступна только для .exe", "orange")
            return 0

        host_commands = []
        for comp in computers:
            try:
                targets = self.deployer.resolve_local_targets(comp, destination)
            except Exception as e:
                self.logger.log(f"Ошибка пути назначения на {comp}: {e}", "red")
                continue
            if not targets:
                self.logger.log(f"Не найдены целевые папки на {comp} для автоустановки", "orange")
                continue
            for target_dir in targets:
                host_commands.append((comp, [str(target_dir / source.name)]))

        if not host_commands:
            return 0

        self.logger.log("Запуск автоустановки через PsExec...", "blue")
        return self.remote_executor.execute_commands(
            host_commands, run_as_admin=run_as_admin, detach=False, prefer_64=True,
        )

    # ── Install mode ─────────────────────────────────────────────────────

    def _run_install_mode(self, computers, file_path, folder_path):
        source_type = self.install_source_var.get()
        dest_dir = self.install_dest_entry.get().strip()
        entrypoint = self.install_entrypoint_entry.get().strip()
        args = self.install_args_entry.get().strip()
        run_as_admin = bool(self.install_admin_var.get())
        psexec_choice = self.install_psexec_choice_var.get()
        prefer_64 = psexec_choice != "psexec"

        if source_type == "file":
            local_file = self.install_file_entry.get().strip() or file_path
            self.logger.log("Копирование установочного файла...", "blue")
            if local_file and dest_dir:
                self.deployer.deploy_file(local_file, computers, dest_dir, replace_local_user=False)
                remote_path = str(PureWindowsPath(dest_dir) / Path(local_file).name)
            else:
                remote_path = ""
        elif source_type == "folder":
            local_folder = self.install_folder_entry.get().strip() or folder_path
            self.logger.log("Копирование папки установки...", "blue")
            if local_folder and dest_dir:
                self.deployer.deploy_folder(local_folder, computers, dest_dir)
                remote_path = str(PureWindowsPath(dest_dir) / Path(local_folder).name / (entrypoint or ""))
            else:
                remote_path = ""
        elif source_type == "remote":
            remote_path = self.install_remote_entry.get().strip()
        else:
            raise ValueError("Неизвестный тип установки")

        command, command_args = self._wrap_command_for_script(remote_path, args)
        self.logger.log(f"Запуск установки: {command} {command_args}".strip(), "blue")
        return self.remote_executor.execute(
            computers, command,
            args=command_args or None,
            run_as_admin=run_as_admin, detach=False,
            prefer_64=prefer_64, psexec_choice=psexec_choice,
        )
