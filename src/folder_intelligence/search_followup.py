"""Modificatori di una richiesta di seguito ("che sia recente", "il più vecchio").

Se una frase continua la ricerca in corso lo decide il modello (router con il contesto); qui si
capisce solo cosa chiede in più, per ordinare i risultati nel verso giusto.
"""

from __future__ import annotations

import re


RECENT = re.compile(r"\b(recent\w*|nuov\w*|ultim\w*|aggiornat\w*|attual\w*|newest|latest|newer|current)\b")
OLD = re.compile(r"\b(vecchi\w*|precedent\w*|scadut\w*|older|oldest|previous)\b")


def modifiers(text: str) -> list[str]:
    """Cosa chiede in più la frase: "recent" (il più nuovo), "old" (il più vecchio)."""
    found = []
    if RECENT.search(text):
        found.append("recent")
    if OLD.search(text):
        found.append("old")
    return found
