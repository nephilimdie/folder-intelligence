"""Nome nuovo a partire da ciò che l'app ha capito del file: data, tipo, emittente, titolo.

"2025-02-05 Bolletta luce gennaio Enel.pdf", "2017-10-13 Carta d'identità.jpg". La data in testa
ordina i file nel Finder. Solo da un contenuto capito davvero (titolo dell'AI o campi del documento):
le etichette di scena di una foto ("art", "adult") darebbero nomi peggiori dell'originale.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ..documents import DocumentFields
from .kind_labels import label

MAX_CHARS = 80
_BAD = re.compile(r"[/:\\\x00-\x1f*?\"<>|]+")
_NAME_DATE = re.compile(r"(20\d{2}|19\d{2})[-_.]?(0[1-9]|1[0-2])[-_.]?(0[1-9]|[12]\d|3[01])")


def date_in_name(stem: str) -> str | None:
    """IMG_20250630_155853 → 2025-06-30 (la data dello scatto, più affidabile di quella di modifica)."""
    m = _NAME_DATE.search(stem)
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else None


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", _BAD.sub(" ", text)).strip(" .-_")


def understood(doc: dict[str, Any]) -> bool:
    """Il contenuto è stato letto (dall'AI o con campi e analisi della foto)."""
    meta = doc.get("metadata") or {}
    return "+ai" in str(doc.get("engine") or "") or bool(meta.get("fields")) or bool(meta.get("photo"))


class NameBuilder:
    def build(self, doc: dict[str, Any]) -> str | None:
        """Nome completo con estensione, o None se dal contenuto non esce un nome migliore."""
        if not understood(doc):
            return None
        meta = doc.get("metadata") or {}
        fields = DocumentFields.from_dict(meta.get("fields"))
        stem = Path(str(doc.get("name") or doc.get("path") or "")).stem
        title = _clean(str(doc.get("title") or ""))
        if title == stem or "+ai" not in str(doc.get("engine") or ""):
            title = ""  # nessun titolo capito dall'AI (passo veloce: il titolo è il vecchio nome)
        issuer = _clean(fields.issuer or "")
        # con un titolo capito: titolo (+ emittente se manca); senza: tipo di documento + emittente
        parts = [title] if title else [label(fields.kind)]
        if issuer and issuer.lower() not in " ".join(parts).lower():
            parts.append(issuer)
        body = _clean(" ".join(p for p in parts if p))
        if not body:
            return None
        date = date_in_name(stem) or fields.date or (str(meta.get("date"))[:10] if meta.get("date") else None)
        name = f"{date} {body}" if date and not body.startswith(date) else body
        return name[:MAX_CHARS].rstrip(" .-") + Path(str(doc.get("name") or "")).suffix.lower()
