"""QBS file processing service.

Handles mass processing (rename / rewrite QueryTemplateAddress) and
single-file editing of QBS condition files.
"""

import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.config.constants import PROCESSED_PREFIXES_FILE
from src.domain.models import FileEntry, MappingRule
from src.domain.protocols import ConsoleLogger, IFileSystem, ILogger


class QbsProcessor:
    """Core business logic for QBS file manipulation."""

    def __init__(
        self,
        file_system: IFileSystem,
        logger: Optional[ILogger] = None,
    ) -> None:
        self._fs = file_system
        self._logger = logger or ConsoleLogger()

    def log(self, message: str, level: str = "info") -> None:
        self._logger.log(message, level)

    # ── Scanning ─────────────────────────────────────────────────────────

    def _scan_folder_entries(self, folder_path: Path) -> List[FileEntry]:
        entries: List[FileEntry] = []
        for file in folder_path.iterdir():
            if not file.is_file():
                continue
            if file.name.startswith("._"):
                continue
            if "_" not in file.name:
                continue
            if file.name == PROCESSED_PREFIXES_FILE:
                continue
            try:
                prefix, rest = file.name.split("_", 1)
            except ValueError:
                continue
            entries.append(FileEntry(path=file, prefix=prefix, rest=rest))
        return entries

    # ── Mass Processing ──────────────────────────────────────────────────

    def process_mass_mappings(
        self,
        folder: str,
        mappings: List[Dict[str, str]],
        *,
        skip_backup: bool = False,
        delete_replaced_files: Optional[bool] = None,
    ) -> int:
        folder_path = Path(folder)
        if not folder_path.is_dir():
            raise ValueError(f"Directory {folder} does not exist")

        if not skip_backup:
            backup_path = self._fs.create_backup(folder_path)
            if backup_path:
                self.log(f"Создан бэкап в: {backup_path}", "grey")
            else:
                self.log("Предупреждение: Не удалось создать бэкап!", "orange")

        history_file = folder_path / PROCESSED_PREFIXES_FILE
        processed_prefixes = self._fs.get_processed_prefixes(history_file)

        self.log(f"--- Start mass processing in {folder} ---", "blue")
        if processed_prefixes:
            self.log(
                f"Ignoring files with prefixes: {', '.join(sorted(processed_prefixes))}",
                "grey",
            )

        entries = self._scan_folder_entries(folder_path)
        self.log(f"Scanned {len(entries)} files once (no re-scan per rule).", "grey")

        rules = [MappingRule.from_dict(m) for m in mappings]
        if len(rules) > 1:
            self.log(f"Applying {len(rules)} mapping rules.", "grey")

        total_count = 0

        for idx, rule in enumerate(rules, start=1):
            delete_on_rename = (
                delete_replaced_files
                if delete_replaced_files is not None
                else bool(rule.old_prefix)
            )

            if len(rules) > 1:
                self.log(
                    f"[{idx}/{len(rules)}] Rule: "
                    f"{rule.old_prefix or 'all'}|{rule.old_qta or 'all'}"
                    f" -> {rule.new_prefix or '(keep)'}|{rule.new_qta or '(keep)'}",
                    "grey",
                )

            rule_changed_any = False
            candidates = (
                [e for e in entries if e.prefix == rule.old_prefix]
                if rule.old_prefix
                else list(entries)
            )

            for entry in candidates:
                try:
                    if not entry.path.exists():
                        continue
                    if not rule.old_prefix and entry.prefix in processed_prefixes:
                        continue

                    rename_needed = bool(rule.new_prefix) and rule.new_prefix != entry.prefix
                    new_name = (
                        f"{rule.new_prefix}_{entry.rest}" if rename_needed else entry.path.name
                    )
                    new_path = folder_path / new_name

                    need_json = bool(rule.old_qta or rule.new_qta)
                    data: Optional[Dict[str, Any]] = None
                    content_changed = False

                    if need_json:
                        data = self._fs.read_json_bom(entry.path)
                        current_qta = str(data.get("QueryTemplateAddress", ""))
                        if rule.old_qta and current_qta != rule.old_qta:
                            continue
                        if rule.new_qta and current_qta != rule.new_qta:
                            data["QueryTemplateAddress"] = rule.new_qta
                            content_changed = True

                    if not rename_needed and not content_changed:
                        continue

                    # Fast path: rename/copy without touching JSON
                    if rename_needed and not content_changed:
                        if delete_on_rename:
                            try:
                                entry.path.replace(new_path)
                            except Exception:
                                shutil.copy2(entry.path, new_path)
                                entry.path.unlink()
                            self.log(f"Created: {new_name}", "green")
                            self.log(f"Removed old file: {entry.path.name}", "grey")
                            entry.path = new_path
                            entry.prefix = rule.new_prefix
                        else:
                            shutil.copy2(entry.path, new_path)
                            self.log(f"Created: {new_name}", "green")
                            entries.append(
                                FileEntry(path=new_path, prefix=rule.new_prefix, rest=entry.rest)
                            )
                        total_count += 1
                        rule_changed_any = True
                        continue

                    # JSON write path (update + optional rename)
                    if data is None:
                        data = self._fs.read_json_bom(entry.path)

                    self._fs.write_json_bom(
                        new_path if rename_needed else entry.path, data
                    )

                    if rename_needed:
                        self.log(f"Created: {new_name}", "green")
                        if delete_on_rename:
                            try:
                                entry.path.unlink()
                                self.log(f"Removed old file: {entry.path.name}", "grey")
                            except Exception as e:
                                self.log(
                                    f"Could not remove old file {entry.path.name}: {e}",
                                    "orange",
                                )
                            entry.path = new_path
                            entry.prefix = rule.new_prefix
                        else:
                            entries.append(
                                FileEntry(
                                    path=new_path, prefix=rule.new_prefix, rest=entry.rest
                                )
                            )
                    else:
                        self.log(f"Updated: {entry.path.name}", "green")

                    total_count += 1
                    rule_changed_any = True

                except Exception as e:
                    self.log(f"Error in file {entry.path.name}: {e}", "red")

            if (
                rule_changed_any
                and rule.new_prefix
                and rule.new_prefix not in processed_prefixes
            ):
                self._fs.add_processed_prefix(history_file, rule.new_prefix)
                processed_prefixes.add(rule.new_prefix)
                self.log(f"Prefix '{rule.new_prefix}' added to history.", "grey")

        self.log(f"--- Done. Processed files: {total_count} ---", "blue")
        return total_count

    def process_mass(
        self,
        folder: str,
        prefix: str,
        new_qta: str,
        old_prefix: str = "",
        old_qta: str = "",
        skip_backup: bool = False,
        delete_replaced_files: Optional[bool] = None,
    ) -> int:
        mappings = [
            {
                "old_prefix": old_prefix or "",
                "old_qta": old_qta or "",
                "new_prefix": prefix or "",
                "new_qta": new_qta or "",
            }
        ]
        return self.process_mass_mappings(
            folder,
            mappings,
            skip_backup=skip_backup,
            delete_replaced_files=delete_replaced_files,
        )

    # ── Single File Editing ──────────────────────────────────────────────

    def update_single_file(
        self,
        file_path: str,
        new_qta: Optional[str] = None,
        conditions: Optional[List] = None,
    ) -> None:
        path = Path(file_path)
        if not path.is_file():
            raise ValueError(f"File {file_path} does not exist")

        backup_path = self._fs.create_backup(path.parent)
        if backup_path:
            self.log(f"Создан бэкап папки в: {backup_path}", "grey")

        data = self._fs.read_json_bom(path)

        if new_qta is not None:
            data["QueryTemplateAddress"] = new_qta

        if conditions is not None:
            data["Conditions"] = conditions

        self._fs.write_json_bom(path, data)
        self.log(f"File {path.name} updated successfully", "green")
