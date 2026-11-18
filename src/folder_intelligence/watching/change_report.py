"""Cosa è cambiato e cosa ha fatto l'app per restare aggiornata (DTO)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ChangeReport:
    updated: int = 0                 # file letti di nuovo (nuovi o modificati)
    removed: int = 0                 # file usciti dall'indice
    rescanned: list[str] = field(default_factory=list)   # cartelle ricontrollate tutte
    first_run: bool = False          # nessun punto di partenza: da ora in poi si segue il registro

    @property
    def anything(self) -> bool:
        return bool(self.updated or self.removed or self.rescanned)
