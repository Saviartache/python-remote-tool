"""File deployment service.

Copies / deletes files and folders across Windows user profiles on
local and remote machines via UNC paths.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path, PureWindowsPath
from typing import Callable, List, Optional, Tuple

from src.config.constants import PROFILE_PATTERN, SKIP_USER_DIRS
from src.domain.protocols import ConsoleLogger, ILogger


class FileDeployer:
    """Deploys files / folders to remote Windows computers."""

    def __init__(self, logger: Optional[ILogger] = None) -> None:
        self._logger = logger or ConsoleLogger()

    def log(self, message: str, level: str = "info") -> None:
        self._logger.log(message, level)

    # ── Host helpers ─────────────────────────────────────────────────────

    def _is_local_host(self, hostname: Optional[str]) -> bool:
        if hostname is None:
            return True
        local_name = os.environ.get("COMPUTERNAME", "").lower()
        return hostname.lower() in ["localhost", "127.0.0.1", local_name]

    def _get_users_root(self, hostname: Optional[str]) -> Path:
        if self._is_local_host(hostname):
            return Path("C:/Users")
        return Path(f"\\\\{hostname}\\C$\\Users")

    def _get_user_profile_dirs(self, hostname: Optional[str]) -> List[Path]:
        base_path = self._get_users_root(hostname)
        if not base_path.exists():
            self.log(f"Путь к профилям пользователей не найден: {base_path}", "orange")
            return []

        profiles: List[Path] = []
        try:
            for user_dir in base_path.iterdir():
                if not user_dir.is_dir():
                    continue
                if user_dir.name.lower() in SKIP_USER_DIRS:
                    continue
                if not PROFILE_PATTERN.match(user_dir.name):
                    continue
                profiles.append(user_dir)
        except Exception as e:
            self.log(f"Ошибка при сканировании профилей на {hostname}: {e}", "red")
        return profiles

    def _get_desktop_dirs(self, hostname: Optional[str]) -> List[Path]:
        desktops: List[Path] = []
        for user_dir in self._get_user_profile_dirs(hostname):
            desktop_path = user_dir / "Desktop"
            if desktop_path.exists():
                desktops.append(desktop_path)
                continue
            alt_desktop = user_dir / "Рабочий стол"
            if alt_desktop.exists():
                desktops.append(alt_desktop)
                continue
            desktops.append(desktop_path)
        return desktops

    def _map_drive_path_to_unc(self, hostname: str, path_str: str) -> Path:
        win_path = PureWindowsPath(path_str)
        if not win_path.drive:
            return Path(path_str)
        drive = win_path.drive.rstrip(":")
        relative_parts = win_path.parts[1:]
        unc = PureWindowsPath(f"\\\\{hostname}\\{drive}$", *relative_parts)
        return Path(str(unc))

    # ── Target resolution ────────────────────────────────────────────────

    def _resolve_targets(self, hostname: Optional[str], destination: str) -> List[Path]:
        dest_raw = (destination or "").strip()
        if not dest_raw:
            raise ValueError("Путь назначения не указан")

        dest_key = dest_raw.lower()
        if dest_key in ["desktop", "рабочий стол", "рабочий_стол"]:
            return self._get_desktop_dirs(hostname)

        if dest_key in ["croot", "c:\\", "c:/", "c:"]:
            if self._is_local_host(hostname):
                return [Path("C:/")]
            return [Path(f"\\\\{hostname}\\C$\\")]

        win_path = PureWindowsPath(dest_raw)
        if win_path.is_absolute() or dest_raw.startswith("\\\\"):
            if hostname and not self._is_local_host(hostname) and not dest_raw.startswith("\\\\"):
                return [self._map_drive_path_to_unc(hostname, dest_raw)]
            return [Path(dest_raw)]

        targets = []
        for user_dir in self._get_user_profile_dirs(hostname):
            targets.append(user_dir / dest_raw)
        return targets

    def resolve_targets(self, hostname: Optional[str], destination: str) -> List[Path]:
        return self._resolve_targets(hostname, destination)

    def _unc_to_local_path(self, hostname: Optional[str], path: Path) -> Path:
        if not hostname or self._is_local_host(hostname):
            return path
        path_str = str(path)
        prefix = f"\\\\{hostname}\\"
        if not path_str.lower().startswith(prefix.lower()):
            return path
        remainder = path_str[len(prefix):]
        parts = remainder.split("\\")
        if not parts or not parts[0].endswith("$"):
            return path
        drive = parts[0].rstrip("$")
        tail = parts[1:]
        return Path(str(PureWindowsPath(f"{drive}:\\", *tail)))

    def resolve_local_targets(self, hostname: Optional[str], destination: str) -> List[Path]:
        return [self._unc_to_local_path(hostname, p) for p in self._resolve_targets(hostname, destination)]

    # ── User replacement helpers ─────────────────────────────────────────

    def _extract_target_username(self, target_dir: Path) -> Optional[str]:
        parts = [p.lower() for p in target_dir.parts]
        for i, part in enumerate(parts):
            if part == "users" and i + 1 < len(parts):
                candidate = target_dir.parts[i + 1]
                return candidate if PROFILE_PATTERN.match(candidate) else None
        return None

    def _find_user_in_bytes(self, data: bytes, utf16: bool) -> Optional[str]:
        if utf16:
            prefix = b"C\x00:\x00\\\x00U\x00s\x00e\x00r\x00s\x00\\\x00"
            idx = data.find(prefix)
            if idx == -1:
                return None
            start = idx + len(prefix)
            end = data.find(b"\\\x00", start)
            if end == -1:
                return None
            try:
                return data[start:end].decode("utf-16le")
            except Exception:
                return None
        prefix_bytes = b"C:\\Users\\"
        idx = data.find(prefix_bytes)
        if idx == -1:
            return None
        start = idx + len(prefix_bytes)
        end = data.find(b"\\", start)
        if end == -1:
            return None
        try:
            return data[start:end].decode("utf-8")
        except Exception:
            return None

    def _replace_user_in_bytes(
        self, data: bytes, old_user: str, new_user: str
    ) -> Tuple[bytes, bool]:
        changed = False
        old_utf16 = f"C:\\Users\\{old_user}\\".encode("utf-16le")
        new_utf16 = f"C:\\Users\\{new_user}\\".encode("utf-16le")
        if old_utf16 in data:
            data = data.replace(old_utf16, new_utf16)
            changed = True
        old_utf8 = f"C:\\Users\\{old_user}\\".encode("utf-8")
        new_utf8 = f"C:\\Users\\{new_user}\\".encode("utf-8")
        if old_utf8 in data:
            data = data.replace(old_utf8, new_utf8)
            changed = True
        return data, changed

    def _ps_quote(self, value: str) -> str:
        return "'" + value.replace("'", "''") + "'"

    def _rewrite_lnk_for_user(
        self, source_path: Path, dest_path: Path, target_user: str
    ) -> bool:
        if os.name != "nt":
            return False

        src = self._ps_quote(str(source_path))
        dst = self._ps_quote(str(dest_path))
        user = self._ps_quote(target_user)

        script = (
            f"$src={src};"
            f"$dst={dst};"
            f"$u={user};"
            "$shell=New-Object -ComObject WScript.Shell;"
            "$sc=$shell.CreateShortcut($src);"
            "$target=$sc.TargetPath;"
            "$args=$sc.Arguments;"
            "$wd=$sc.WorkingDirectory;"
            "$icon=$sc.IconLocation;"
            "function Replace-User([string]$s,[string]$u){"
            " if([string]::IsNullOrEmpty($s)){return $s};"
            " return ($s -replace 'C:\\\\Users\\\\[^\\\\]+', ('C:\\\\Users\\\\'+$u));"
            "}"
            "$target=Replace-User $target $u;"
            "$wd=Replace-User $wd $u;"
            "$icon=Replace-User $icon $u;"
            "$ns=$shell.CreateShortcut($dst);"
            "$ns.TargetPath=$target;"
            "$ns.Arguments=$args;"
            "$ns.WorkingDirectory=$wd;"
            "if($icon){$ns.IconLocation=$icon};"
            "$ns.Save();"
        )

        try:
            result = subprocess.run(
                [
                    "powershell", "-NoProfile", "-NonInteractive",
                    "-ExecutionPolicy", "Bypass", "-Command", script,
                ],
                capture_output=True, text=True, check=False,
            )
            if result.returncode == 0:
                return True
            self.log(f"PowerShell .lnk ошибка: {result.stderr.strip()}", "orange")
            return False
        except Exception as e:
            self.log(f"PowerShell .lnk ошибка: {e}", "orange")
            return False

    def _copytree_fast(self, source: Path, dest_path: Path) -> bool:
        if os.name != "nt":
            return False
        try:
            result = subprocess.run(
                [
                    "robocopy", str(source), str(dest_path),
                    "/E", "/COPY:DAT", "/R:1", "/W:1",
                    "/NFL", "/NDL", "/NJH", "/NJS", "/NP",
                ],
                capture_output=True, text=True, check=False,
            )
            if result.returncode <= 7:
                return True
            self.log(f"Robocopy ошибка: {result.stderr.strip()}", "orange")
            return False
        except Exception as e:
            self.log(f"Robocopy ошибка: {e}", "orange")
            return False

    # ── Deploy operations ────────────────────────────────────────────────

    def deploy_file(
        self,
        file_path: str,
        computers: List[Optional[str]],
        destination: str,
        replace_local_user: bool = False,
    ) -> int:
        source = Path(file_path)
        if not source.is_file():
            raise ValueError(f"Файл не найден: {file_path}")

        source_bytes: Optional[bytes] = None
        source_user: Optional[str] = None
        if replace_local_user:
            try:
                source_bytes = source.read_bytes()
                source_user = self._find_user_in_bytes(
                    source_bytes, utf16=True
                ) or self._find_user_in_bytes(source_bytes, utf16=False)
            except Exception as e:
                self.log(f"Не удалось прочитать файл для замены пользователя: {e}", "orange")

        total_copied = 0
        for comp in computers:
            comp_label = comp or "localhost"
            self.log(f"--- Копирование на {comp_label} ---", "blue")

            try:
                targets = self._resolve_targets(comp, destination)
            except Exception as e:
                self.log(f"Ошибка вычисления пути назначения на {comp_label}: {e}", "red")
                continue

            if not targets:
                self.log(f"Не найдены целевые папки на {comp_label}", "orange")
                continue

            for target_dir in targets:
                try:
                    if not target_dir.exists():
                        target_dir.mkdir(parents=True, exist_ok=True)
                    dest_path = target_dir / source.name

                    if replace_local_user and source_bytes and source_user:
                        target_user = self._extract_target_username(target_dir)
                        if target_user and target_user != source_user:
                            if source.suffix.lower() == ".lnk":
                                if self._rewrite_lnk_for_user(source, dest_path, target_user):
                                    self.log(f"Ярлык с заменой пользователя: {dest_path}", "green")
                                else:
                                    shutil.copy2(source, dest_path)
                                    self.log(f"Файл скопирован: {dest_path}", "green")
                            elif source.suffix.lower() == ".url":
                                new_bytes, changed = self._replace_user_in_bytes(
                                    source_bytes, source_user, target_user
                                )
                                if changed:
                                    dest_path.write_bytes(new_bytes)
                                    shutil.copystat(source, dest_path)
                                    self.log(f"Файл с заменой пользователя: {dest_path}", "green")
                                else:
                                    shutil.copy2(source, dest_path)
                                    self.log(f"Файл скопирован: {dest_path}", "green")
                            else:
                                shutil.copy2(source, dest_path)
                                self.log(f"Файл скопирован: {dest_path}", "green")
                        else:
                            shutil.copy2(source, dest_path)
                            self.log(f"Файл скопирован: {dest_path}", "green")
                    else:
                        shutil.copy2(source, dest_path)
                        self.log(f"Файл скопирован: {dest_path}", "green")
                    total_copied += 1
                except Exception as e:
                    self.log(f"Ошибка копирования в {target_dir}: {e}", "red")

        self.log(f"--- Готово. Файлов скопировано: {total_copied} ---", "blue")
        return total_copied

    def deploy_folder(
        self,
        folder_path: str,
        computers: List[Optional[str]],
        destination: str,
    ) -> int:
        source = Path(folder_path)
        if not source.is_dir():
            raise ValueError(f"Папка не найдена: {folder_path}")

        total_copied = 0
        total_hosts = len(computers)
        for host_idx, comp in enumerate(computers, start=1):
            comp_label = comp or "localhost"
            self.log(f"[{host_idx}/{total_hosts}] Копирование папки на {comp_label}", "blue")

            try:
                targets = self._resolve_targets(comp, destination)
            except Exception as e:
                self.log(f"Ошибка вычисления пути назначения на {comp_label}: {e}", "red")
                continue

            if not targets:
                self.log(f"Не найдены целевые папки на {comp_label}", "orange")
                continue

            total_targets = len(targets)
            for target_idx, target_dir in enumerate(targets, start=1):
                try:
                    self.log(
                        f"  [{host_idx}/{total_hosts} | {target_idx}/{total_targets}] -> {target_dir}",
                        "grey",
                    )
                    if not target_dir.exists():
                        target_dir.mkdir(parents=True, exist_ok=True)
                    dest_path = target_dir / source.name
                    if dest_path.exists():
                        self.log(f"  Удаление существующей папки: {dest_path}", "orange")
                        shutil.rmtree(dest_path)
                    self.log(f"  Копирование: {source} -> {dest_path}", "grey")
                    if not self._copytree_fast(source, dest_path):
                        shutil.copytree(source, dest_path)
                    total_copied += 1
                    self.log(f"  Успех: {dest_path}", "green")
                except Exception as e:
                    self.log(f"Ошибка копирования в {target_dir}: {e}", "red")

        self.log(f"--- Готово. Папок скопировано: {total_copied} ---", "blue")
        return total_copied

    def delete_file(
        self,
        file_path: str,
        computers: List[Optional[str]],
        destination: str,
    ) -> int:
        source = Path(file_path)
        if not source.name:
            raise ValueError("Имя файла не указано")

        total_deleted = 0
        total_hosts = len(computers)
        for host_idx, comp in enumerate(computers, start=1):
            comp_label = comp or "localhost"
            self.log(f"[{host_idx}/{total_hosts}] Удаление файла на {comp_label}", "blue")

            try:
                targets = self._resolve_targets(comp, destination)
            except Exception as e:
                self.log(f"Ошибка вычисления пути назначения на {comp_label}: {e}", "red")
                continue

            if not targets:
                self.log(f"Не найдены целевые папки на {comp_label}", "orange")
                continue

            total_targets = len(targets)
            for target_idx, target_dir in enumerate(targets, start=1):
                try:
                    dest_path = target_dir / source.name
                    self.log(
                        f"  [{host_idx}/{total_hosts} | {target_idx}/{total_targets}] -> {dest_path}",
                        "grey",
                    )
                    if dest_path.exists():
                        dest_path.unlink()
                        total_deleted += 1
                        self.log(f"  Удален: {dest_path}", "green")
                    else:
                        self.log(f"  Не найден: {dest_path}", "orange")
                except Exception as e:
                    self.log(f"Ошибка удаления в {target_dir}: {e}", "red")

        self.log(f"--- Готово. Файлов удалено: {total_deleted} ---", "blue")
        return total_deleted

    def delete_folder(
        self,
        folder_path: str,
        computers: List[Optional[str]],
        destination: str,
    ) -> int:
        source = Path(folder_path)
        if not source.name:
            raise ValueError("Имя папки не указано")

        total_deleted = 0
        total_hosts = len(computers)
        for host_idx, comp in enumerate(computers, start=1):
            comp_label = comp or "localhost"
            self.log(f"[{host_idx}/{total_hosts}] Удаление папки на {comp_label}", "blue")

            try:
                targets = self._resolve_targets(comp, destination)
            except Exception as e:
                self.log(f"Ошибка вычисления пути назначения на {comp_label}: {e}", "red")
                continue

            if not targets:
                self.log(f"Не найдены целевые папки на {comp_label}", "orange")
                continue

            total_targets = len(targets)
            for target_idx, target_dir in enumerate(targets, start=1):
                try:
                    dest_path = target_dir / source.name
                    self.log(
                        f"  [{host_idx}/{total_hosts} | {target_idx}/{total_targets}] -> {dest_path}",
                        "grey",
                    )
                    if dest_path.exists():
                        shutil.rmtree(dest_path)
                        total_deleted += 1
                        self.log(f"  Удалена: {dest_path}", "green")
                    else:
                        self.log(f"  Не найдена: {dest_path}", "orange")
                except Exception as e:
                    self.log(f"Ошибка удаления в {target_dir}: {e}", "red")

        self.log(f"--- Готово. Папок удалено: {total_deleted} ---", "blue")
        return total_deleted
