"""Una cartella che l'app conosce, con il suo peso per l'ordine dei suggerimenti (DTO)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .folder_source import FolderSource


@dataclass(frozen=True)
class KnownFolder:
    path: Path
    source: FolderSource
    files: int = 0        # file indicizzati dentro (più file = proposta prima)

    @property
    def name(self) -> str:
        return self.path.name or str(self.path)

    @property
    def weight(self) -> float:
        return self.source.weight + self.files

    @property
    def display(self) -> str:
        home = str(Path.home())
        text = str(self.path)
        return "~" + text[len(home):] if text.startswith(home) else text
