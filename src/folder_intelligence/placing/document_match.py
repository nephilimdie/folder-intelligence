"""Due file sono lo stesso documento (fronte e retro, pagina 1 e 2) se l'AI li ha riconosciuti dello
stesso tipo e condividono ciò che lo identifica: il numero del documento o il titolare. Il numero si
cerca anche dentro il testo dell'altro lato (la riga MRZ del retro ripete quello del fronte)."""

from __future__ import annotations

import re
from typing import Any

MIN_NUMBER = 5


class DocumentMatch:
    @staticmethod
    def same(a: dict[str, Any], b: dict[str, Any]) -> bool:
        fa, fb = DocumentMatch._fields(a), DocumentMatch._fields(b)
        kind_a, kind_b = fa.get("kind") or "other", fb.get("kind") or "other"
        if kind_a == "other" or kind_a != kind_b:
            return False
        na, nb = DocumentMatch._compact(fa.get("number")), DocumentMatch._compact(fb.get("number"))
        ta, tb = DocumentMatch._compact(a.get("text")), DocumentMatch._compact(b.get("text"))
        for number in {na, nb} - {""}:   # the same number on both sides, as a field or in the text
            if len(number) >= MIN_NUMBER and (number == na or number in ta) and (number == nb or number in tb):
                return True
        holders = (DocumentMatch._person(fa.get("holder")), DocumentMatch._person(fb.get("holder")))
        return bool(holders[0]) and holders[0] == holders[1]

    @staticmethod
    def _fields(doc: dict[str, Any]) -> dict[str, Any]:
        return ((doc.get("metadata") or {}).get("fields")) or {}

    @staticmethod
    def _compact(value: Any) -> str:
        """Senza spazi, punti e segni: "CA7 0719RS" e "CA70719RS" sono lo stesso numero."""
        return re.sub(r"[^A-Z0-9]", "", str(value or "").upper())

    @staticmethod
    def _person(value: Any) -> str:
        """Il nome come insieme di parole: "Bassetto Stefano" = "STEFANO BASSETTO"."""
        words = re.findall(r"[a-zà-ÿ]{2,}", str(value or "").lower())
        return " ".join(sorted(words))
