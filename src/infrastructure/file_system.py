"""File-system operations: JSON I/O, backups, history tracking.

Implements the IFileSystem protocol for use by domain services.
"""

import datetime
import getpass
import json
import os
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from src.config.constants import BACKUP_DIR_NAME


class FileSystemService:
    """Concrete IFileSystem implementation using local / UNC paths."""

    # ── JSON I/O ─────────────────────────────────────────────────────────

    def read_json_bom(self, path: Path) -> Dict[str, Any]:
        """Reads JSON from a file, handling UTF-8 with BOM."""
        with open(path, "r", encoding="utf-8-sig") as f:
            return json.load(f)

    def write_json_bom(self, path: Path, data: Dict[str, Any]) -> None:
        """Writes JSON to a file with UTF-8 BOM and indentation."""
        with open(path, "w", encoding="utf-8-sig") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # ── Backups ──────────────────────────────────────────────────────────

    @staticmethod
    def _derive_backup_base(source_folder: Path) -> Path:
        documents_dir: Optional[Path] = None
        for p in (source_folder,) + tuple(source_folder.parents):
            try:
                if p.name.lower() == "documents":
                    documents_dir = p
                    break
            except Exception:
                continue

        backup_base = (
            (documents_dir / BACKUP_DIR_NAME)
            if documents_dir
            else (source_folder.parent / BACKUP_DIR_NAME)
        )

        # Never put backups inside the folder being zipped
        try:
            backup_base.relative_to(source_folder)
            backup_base = source_folder.parent / BACKUP_DIR_NAME
        except ValueError:
            pass

        return backup_base

    @staticmethod
    def _extract_account_name(source_folder: Path) -> Optional[str]:
        parts = source_folder.parts
        for i, part in enumerate(parts):
            if part.lower() == "users" and i + 1 < len(parts):
                return parts[i + 1] or None
        return None

    def create_backup(self, source_folder: Path) -> Optional[Path]:
        """Creates a ZIP backup of *source_folder*."""
        try:
            if not source_folder.exists():
                return None

            backup_base = self._derive_backup_base(source_folder)
            backup_base.mkdir(parents=True, exist_ok=True)

            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            account_name = self._extract_account_name(source_folder)
            if not account_name:
                account_name = os.environ.get("USERNAME") or getpass.getuser() or "unknown"

            archive_name = f"{timestamp}_{account_name}_{source_folder.name}"
            archive_path = backup_base / archive_name

            shutil.make_archive(str(archive_path), "zip", source_folder)
            return Path(f"{archive_path}.zip")
        except Exception as e:
            print(f"Ошибка при создании бэкапа (архива): {e}")
            return None

    # ── Prefix History ───────────────────────────────────────────────────

    def get_processed_prefixes(self, history_file: Path) -> Set[str]:
        if not history_file.exists():
            return set()
        try:
            with open(history_file, "r", encoding="utf-8") as f:
                return {line.strip() for line in f if line.strip()}
        except Exception:
            return set()

    def add_processed_prefix(self, history_file: Path, prefix: str) -> None:
        try:
            with open(history_file, "a", encoding="utf-8") as f:
                f.write(f"{prefix}\n")
        except Exception:
            pass

    # ── Mapping File ─────────────────────────────────────────────────────

    def parse_mapping_file(self, path: Path) -> List[Dict[str, str]]:
        """Parses a pipe-delimited mapping file (old_p|old_q|new_p|new_q)."""
        mappings: List[Dict[str, str]] = []
        if not path.exists():
            return mappings

        try:
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or "|" not in line:
                        continue
                    parts = line.split("|")
                    if len(parts) != 4:
                        continue
                    old_p, old_q, new_p, new_q = (p.strip() for p in parts)
                    mappings.append(
                        {
                            "old_prefix": "" if old_p.lower() == "null" else old_p,
                            "old_qta": "" if old_q.lower() == "null" else old_q,
                            "new_prefix": "" if new_p.lower() == "null" else new_p,
                            "new_qta": "" if new_q.lower() == "null" else new_q,
                        }
                    )
        except Exception as e:
            print(f"Ошибка при чтении файла сопоставления: {e}")

        return mappings
