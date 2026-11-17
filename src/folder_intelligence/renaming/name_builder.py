"""Nome nuovo a partire da ciò che l'app ha capito del file: data, tipo, emittente, titolo.

"2025-02-05 Bolletta Enel luce gennaio.pdf", "2017-10-13 Documento d'identità.jpg",
"2025-08-14 Spiaggia.jpg". La data in testa ordina i file nel Finder.
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any

from ..documents import DocumentFields
from ..people.scene_labels import to_italian
from .kind_labels import label

MAX_CHARS = 80
_BAD = re.compile(r"[/:\\\x00-\x1f*?\"<>|]+")


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", _BAD.sub(" ", text)).strip(" .-_")


def _understood(doc: dict[str, Any]) -> bool:
    meta = doc.get("metadata") or {}
    return "+ai" in str(doc.get("engine") or "") or bool(meta.get("fields")) or bool(meta.get("photo"))


class NameBuilder:
    def build(self, doc: dict[str, Any]) -> str | None:
        """Nome completo con estensione, o None se il contenuto non è ancora stato capito."""
        if not _understood(doc):
            return None
        meta = doc.get("metadata") or {}
        fields = DocumentFields.from_dict(meta.get("fields"))
        photo = meta.get("photo") or {}
        date = fields.date or (str(meta.get("date"))[:10] if meta.get("date") else None)
        title = _clean(str(doc.get("title") or ""))
        stem = Path(str(doc.get("name") or doc.get("path") or "")).stem
        if title == stem:
            title = ""  # titolo = vecchio nome (passo veloce): non dice niente
        issuer = _clean(fields.issuer or "")
        # con un titolo capito: titolo (+ emittente se manca); senza: tipo di documento + emittente
        parts = [title] if title else [label(fields.kind)]
        if issuer and issuer.lower() not in " ".join(parts).lower():
            parts.append(issuer)
        if not any(parts) and photo.get("labels"):   # foto: la scena
            parts.append(to_italian(photo["labels"][0]).capitalize())
            date = date or datetime.fromtimestamp(float(doc.get("mtime") or 0)).strftime("%Y-%m-%d")
        body = _clean(" ".join(p for p in parts if p))
        if not body:
            return None
        name = f"{date} {body}" if date and not body.startswith(date) else body
        return name[:MAX_CHARS].rstrip(" .-") + Path(str(doc.get("name") or "")).suffix.lower()
