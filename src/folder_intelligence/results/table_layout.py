"""Che tabella serve per dei file trovati: si guarda cosa sono (fatture, foto, audio, contratti…) e si
scelgono le colonne che aiutano a scegliere. Strategy: ogni impaginazione dice le sue colonne."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

MONEY_KINDS = {"invoice", "bill", "receipt", "payslip", "bank_statement", "tax_document"}
PAPER_KINDS = {"contract", "letter", "id_document", "ticket", "certificate"}
# letti prima che esistesse il tipo "documento fiscale": un CUD non è un documento d'identità
UNSURE_KINDS = {"", "other", "id_document", "certificate"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".gif", ".webp", ".tif", ".tiff", ".dng", ".raw"}
MEDIA_EXT = {".mp3", ".m4a", ".wav", ".aac", ".flac", ".ogg", ".opus", ".mp4", ".mov", ".m4v", ".mkv", ".avi"}


class TableLayout(str, Enum):
    MONEY = "money"          # fatture, bollette, scontrini, buste paga: chi, quando, quanto
    PHOTOS = "photos"        # foto: quando, con cosa, quanto grandi
    MEDIA = "media"          # audio e video: quanto durano
    PAPERS = "papers"        # contratti, lettere, documenti: che cos'è, di chi, quando
    CODE = "code"            # sorgenti e configurazioni: dove, quando cambiati, quanto pesano
    DOCUMENTS = "documents"  # tutto il resto

    @property
    def columns(self) -> list[str]:
        return {
            TableLayout.MONEY: ["kind", "issuer", "date", "amount"],
            TableLayout.PHOTOS: ["taken", "camera", "pixels"],
            TableLayout.MEDIA: ["duration", "date"],
            TableLayout.PAPERS: ["kind", "issuer", "date"],
            TableLayout.CODE: ["folder", "modified", "size"],
            TableLayout.DOCUMENTS: ["kind", "pages", "folder", "date"],
        }[self]


@dataclass(frozen=True)
class FileFacts:
    """Quello che l'indice sa di un file, ridotto a ciò che serve alla tabella."""
    path: str
    category: str
    kind: str          # tipo di documento letto ("invoice"…), "" se non noto
    meta: dict[str, Any]

    @classmethod
    def of(cls, path: str, doc: dict[str, Any] | None) -> "FileFacts":
        doc = doc or {}
        meta = doc.get("metadata") or {}
        kind = str((meta.get("fields") or {}).get("kind") or meta.get("doc_type") or "").lower()
        if kind in UNSURE_KINDS and _is_tax(" ".join(str(doc.get(k) or "") for k in ("name", "title", "description"))
                                            + " " + Path(path).name):
            kind = "tax_document"
        return cls(path, str(doc.get("category") or ""), "" if kind == "other" else kind, meta)

    @property
    def ext(self) -> str:
        return Path(self.path).suffix.lower()


TOP = 20   # i primi risultati sono quelli che contano per capire cosa si cerca


def choose(facts: list[FileFacts], amounts: int, query: str = "") -> TableLayout:
    """L'impaginazione per ciò che si cerca: una richiesta di fatture o bollette vuole l'importo; altrimenti
    quella che serve alla maggioranza dei primi file (una fattura su cinque non fa una tabella di fatture)."""
    from .. import vocab

    text = query.lower()
    if any(word in text for word in vocab.words("result_table.money")):
        return TableLayout.MONEY
    facts = facts[:TOP]
    if not facts:
        return TableLayout.DOCUMENTS
    half = len(facts) / 2
    votes: Counter = Counter()
    for f in facts:
        if f.kind in MONEY_KINDS:
            votes[TableLayout.MONEY] += 1
        elif f.kind in PAPER_KINDS:
            votes[TableLayout.PAPERS] += 1
        elif f.category in ("immagini", "screenshot") or f.ext in IMAGE_EXT:
            votes[TableLayout.PHOTOS] += 1
        elif f.category in ("audio", "video") or f.ext in MEDIA_EXT:
            votes[TableLayout.MEDIA] += 1
        elif f.category == "codice":
            votes[TableLayout.CODE] += 1
    if amounts >= half:
        votes[TableLayout.MONEY] += amounts
    layout, count = votes.most_common(1)[0] if votes else (TableLayout.DOCUMENTS, 0)
    return layout if count >= half else TableLayout.DOCUMENTS


def _is_tax(text: str) -> bool:
    import re

    from .. import vocab

    words = "|".join(re.escape(w) for w in vocab.words("result_table.tax"))
    return bool(words) and re.search(rf"(?<![a-z0-9])({words})(?![a-z0-9])", text.lower()) is not None
