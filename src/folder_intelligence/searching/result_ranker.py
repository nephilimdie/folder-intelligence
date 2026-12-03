"""Ordine finale dei risultati secondo l'intenzione della ricerca (vedi `QueryIntent`).

1. "mio …": se ci sono documenti con il tuo nome e cognome, restano solo quelli;
2. prima i file il cui titolo o nome contiene le parole cercate (un'email di conferma non scavalca un CV),
   e tra questi i documenti veri (PDF, Word, Pages…) prima dei testi estratti;
3. "aggiornato/ultimo": dentro ciascun gruppo, i più recenti prima; altrimenti l'ordine di pertinenza.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from ..results.constants import TYPE_GROUPS
from .query_intent import QueryIntent

OWNER_TEXT = 3000   # il nome di chi usa l'app si cerca nel titolo, nel nome del file e all'inizio del testo
# documenti veri (non testi estratti, note o email salvate): "il mio cv" è un PDF o un Word, non un .txt
DOCUMENTS = {".pdf", ".doc", ".docx", ".pages", ".odt", ".rtf", ".key", ".pptx", ".xlsx", ".numbers"}


class ResultRanker:
    def __init__(self, owner: str = "") -> None:
        self.owner = [w.lower() for w in owner.split() if len(w) > 1]

    def rank(self, hits: list[Any], intent: QueryIntent) -> list[Any]:
        if intent.mine and self.owner:
            own = [h for h in hits if self._is_owners(h)]
            hits = own or hits
        order = {id(h): i for i, h in enumerate(hits)}

        wanted = set().union(*(TYPE_GROUPS.get(k, set()) for k in intent.kinds)) if intent.kinds else set()

        def key(h: Any) -> tuple:
            ext = Path(h.path).suffix.lower()
            if wanted:   # "il vocale dove…": prima i file audio (preferenza, non filtro)
                return (ext not in wanted, -_when(h) if intent.recent else order[id(h)])
            strong = self._names_it(h, intent.words)
            return (not strong, ext not in DOCUMENTS, -_when(h) if intent.recent else order[id(h)])

        return sorted(hits, key=key)

    def _is_owners(self, h: Any) -> bool:
        doc = h.doc or {}
        text = " ".join([doc.get("title") or "", Path(h.path).stem.replace("_", " "),
                         (doc.get("text") or "")[:OWNER_TEXT]]).lower()
        return all(w in text for w in self.owner)

    @staticmethod
    def _names_it(h: Any, words: list[str]) -> bool:
        doc = h.doc or {}
        label = f"{doc.get('title') or ''} {Path(h.path).stem} {' '.join(doc.get('tags') or [])}".lower()
        label = label.replace("_", " ")
        return bool(words) and any(w in label for w in words)


def _when(h: Any) -> float:
    doc = h.doc or {}
    date = (doc.get("metadata") or {}).get("date") if isinstance(doc.get("metadata"), dict) else None
    if date:
        try:
            return datetime.fromisoformat(str(date)[:10]).timestamp()
        except ValueError:
            pass
    return float(doc.get("mtime") or 0)
