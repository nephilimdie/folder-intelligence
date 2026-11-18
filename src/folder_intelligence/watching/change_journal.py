"""Strategy pattern per il registro delle modifiche ai file (su macOS: FSEvents)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from .folder_change import FolderChange


class ChangeJournal(ABC):
    @abstractmethod
    def available(self) -> bool:
        """True se il sistema tiene un registro consultabile."""

    @abstractmethod
    def current_id(self) -> int:
        """Il numero dell'ultima modifica registrata (il "segnalibro" da cui ripartire)."""

    @abstractmethod
    def changes_since(self, roots: list[Path], since: int) -> list[FolderChange]:
        """Le modifiche sotto `roots` dopo il segnalibro `since`, anche se l'app era chiusa."""
