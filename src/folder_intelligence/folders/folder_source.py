"""Da dove l'app conosce una cartella: decide quale proporre prima."""

from __future__ import annotations

from enum import Enum


class FolderSource(str, Enum):
    WATCHED = "watched"      # sorvegliata nelle impostazioni
    WORKING = "working"      # dentro la cartella di lavoro
    STANDARD = "standard"    # Scrivania, Documenti, Download…
    INDEXED = "indexed"      # contiene file indicizzati
    NESTED = "nested"        # sottocartella di una sorvegliata o standard
    HOME = "home"            # trovata scansionando la home all'avvio

    @property
    def weight(self) -> float:
        return {"watched": 1000.0, "working": 500.0, "standard": 300.0, "indexed": 100.0, "nested": 50.0,
                "home": 20.0}[self.value]
