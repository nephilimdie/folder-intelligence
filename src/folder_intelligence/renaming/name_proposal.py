"""Un nome nuovo proposto per un file, o il motivo per cui non lo si rinomina (DTO)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .skip_reason import SkipReason


@dataclass(frozen=True)
class NameProposal:
    path: Path
    new_name: str | None          # None = da lasciare così
    reason: SkipReason | None = None   # perché no (non letto, nome già chiaro…)
