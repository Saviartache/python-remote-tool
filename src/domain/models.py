"""Domain data models."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict


@dataclass
class FileEntry:
    """Represents a QBS file with its parsed prefix and remaining name."""

    path: Path
    prefix: str
    rest: str  # Part of the filename after the first underscore


@dataclass
class MappingRule:
    """Single mapping rule for QBS file transformation."""

    old_prefix: str = ""
    old_qta: str = ""
    new_prefix: str = ""
    new_qta: str = ""

    # ── Factory ──────────────────────────────────────────────────────────

    @classmethod
    def from_dict(cls, data: Dict[str, str]) -> "MappingRule":
        return cls(
            old_prefix=cls._normalize(data.get("old_prefix", "")),
            old_qta=cls._normalize(data.get("old_qta", "")),
            new_prefix=cls._normalize(data.get("new_prefix", "")),
            new_qta=cls._normalize(data.get("new_qta", "")),
        )

    def to_dict(self) -> Dict[str, str]:
        return {
            "old_prefix": self.old_prefix,
            "old_qta": self.old_qta,
            "new_prefix": self.new_prefix,
            "new_qta": self.new_qta,
        }

    @staticmethod
    def _normalize(value: str) -> str:
        value = value.strip()
        return "" if value.lower() == "null" else value
