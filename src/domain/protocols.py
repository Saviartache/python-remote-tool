"""Abstract protocols (interfaces) for dependency inversion.

Domain services depend on these abstractions rather than concrete
implementations, enabling loose coupling and testability.
"""

from __future__ import annotations

from pathlib import Path
from typing import (
    Any,
    Dict,
    List,
    Optional,
    Protocol,
    Set,
    runtime_checkable,
)


# ── Logging ──────────────────────────────────────────────────────────────────


@runtime_checkable
class ILogger(Protocol):
    """Abstraction for all logging in the application."""

    def log(self, message: str, level: str = "info") -> None: ...


class ConsoleLogger:
    """Default ILogger implementation that prints to stdout."""

    def log(self, message: str, level: str = "info") -> None:
        print(f"[{level}] {message}")


# ── File System ──────────────────────────────────────────────────────────────


@runtime_checkable
class IFileSystem(Protocol):
    """File-system operations required by domain services."""

    def read_json_bom(self, path: Path) -> Dict[str, Any]: ...

    def write_json_bom(self, path: Path, data: Dict[str, Any]) -> None: ...

    def create_backup(self, source_folder: Path) -> Optional[Path]: ...

    def get_processed_prefixes(self, history_file: Path) -> Set[str]: ...

    def add_processed_prefix(self, history_file: Path, prefix: str) -> None: ...

    def parse_mapping_file(self, path: Path) -> List[Dict[str, str]]: ...


# ── Path Resolver ────────────────────────────────────────────────────────────


@runtime_checkable
class IPathResolver(Protocol):
    """Resolves computer lists and target folder paths."""

    def get_computers(self, comp_value: str) -> List[Optional[str]]: ...

    def get_target_folders(
        self, hostname: Optional[str], relative_folder: Optional[str] = None
    ) -> List[str]: ...


# ── Active Directory ─────────────────────────────────────────────────────────


@runtime_checkable
class IActiveDirectoryService(Protocol):
    """Active Directory search operations."""

    def fetch_workstations(
        self,
        username: Optional[str] = None,
        password: Optional[str] = None,
        domain: Optional[str] = None,
        base_dn: Optional[str] = None,
        use_ntlm: bool = False,
        logger: Optional[ILogger] = None,
    ) -> List[dict]: ...
