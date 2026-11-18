"""Una modifica in una cartella, letta dal registro di macOS (DTO)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .change_kind import ChangeKind


@dataclass(frozen=True)
class FolderChange:
    path: Path
    kind: ChangeKind
    is_dir: bool = False
