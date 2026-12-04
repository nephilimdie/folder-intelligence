"""Modificatori di una richiesta di seguito ("che sia recente", "il più vecchio").

Se una frase continua la ricerca in corso lo decide il modello (router con il contesto); qui si
capisce solo cosa chiede in più, per ordinare i risultati nel verso giusto.
"""

from __future__ import annotations

import re
from . import vocab


RECENT = re.compile(rf"\b({vocab.alt('refine.recent')})\b")
OLD = re.compile(rf"\b({vocab.alt('refine.old')})\b")
EXPENSIVE = re.compile(rf"({vocab.alt('refine.expensive')})")
CHEAP = re.compile(rf"({vocab.alt('refine.cheap')})")
AMOUNT_ORDERS = {"expensive", "cheap"}


def modifiers(text: str) -> list[str]:
    """Cosa chiede in più la frase: "recent" (il più nuovo), "old" (il più vecchio)."""
    found = []
    if RECENT.search(text):
        found.append("recent")
    if OLD.search(text):
        found.append("old")
    if EXPENSIVE.search(text):
        found.append("expensive")
    if CHEAP.search(text):
        found.append("cheap")
    return found
