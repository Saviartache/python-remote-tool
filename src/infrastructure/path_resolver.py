"""Path resolution utilities.

Implements the IPathResolver protocol: resolves computer lists and
discovers target folders on local / remote Windows machines.
"""

import os
from pathlib import Path
from typing import List, Optional

from src.config.constants import DEFAULT_SUBFOLDER, SKIP_USER_DIRS


class PathResolverService:
    """Concrete IPathResolver implementation."""

    def get_computers(self, comp_value: str) -> List[Optional[str]]:
        """Parses a /comp argument into a list of hostnames (or ``[None]``)."""
        if not comp_value:
            return [None]

        if os.path.isfile(comp_value):
            try:
                with open(comp_value, "r", encoding="utf-8") as f:
                    return [line.strip() for line in f if line.strip()]
            except Exception as e:
                print(f"Ошибка при чтении файла со списком компьютеров: {e}")
                return []

        return [comp_value]

    def get_target_folders(
        self, hostname: Optional[str], relative_folder: Optional[str] = None
    ) -> List[str]:
        """Discovers target folders on a Windows machine."""
        default_subfolder = Path(DEFAULT_SUBFOLDER)

        if hostname is None:
            if relative_folder:
                path = Path(relative_folder)
                if path.is_absolute():
                    return [str(path)] if path.exists() else []
                home_target = Path.home() / relative_folder
                if home_target.exists():
                    return [str(home_target)]
                cwd_target = Path.cwd() / relative_folder
                if cwd_target.exists():
                    return [str(cwd_target)]
            else:
                default_path = Path.home() / default_subfolder
                return [str(default_path)] if default_path.exists() else []
            return []

        is_local = hostname.lower() in [
            "localhost",
            "127.0.0.1",
            os.environ.get("COMPUTERNAME", "").lower(),
        ]

        base_path = Path("C:/Users") if is_local else Path(f"\\\\{hostname}\\C$\\Users")

        if not base_path.exists():
            print(f"Предупреждение: Путь к профилям пользователей не найден: {base_path}")
            return []

        subfolder = Path(relative_folder) if relative_folder else default_subfolder
        folders: List[str] = []

        try:
            for user_dir in base_path.iterdir():
                if not user_dir.is_dir():
                    continue
                if user_dir.name.lower() in SKIP_USER_DIRS:
                    continue
                target = user_dir / subfolder
                if target.exists():
                    folders.append(str(target))
        except Exception as e:
            print(f"Ошибка при поиске папок на {hostname}: {e}")

        return folders
