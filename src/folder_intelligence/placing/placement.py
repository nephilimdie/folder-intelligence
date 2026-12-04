"""Una cartella proposta per un file, con il perché (DTO)."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class Placement:
    folder: str                      # percorso completo
    reason: str = ""
    new: bool = False                # la cartella non esiste ancora: verrà creata spostando il file
    similar: int = 0                 # file simili che ci sono già
    samples: list[str] = field(default_factory=list)   # alcuni di quei file (nomi)
    display: str = ""                # "~/Documents/Clienti" (vedi `shown`)
    same_name: bool = False          # lì c'è già un file con lo stesso nome (questo avrà " (1)")

    def __post_init__(self) -> None:
        self.display = self.display or self.shown(Path(self.folder), Path.home())

    @staticmethod
    def shown(path: Path, home: Path) -> str:
        return "~/" + path.relative_to(home).as_posix() if home in path.parents else str(path)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
