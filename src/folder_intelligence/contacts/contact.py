"""Un contatto (DTO): il nome da mostrare, un identificativo stabile e la fonte da cui viene."""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass


def normalize_name(text: str) -> str:
    """"Élodie  Rossi" → "elodie rossi": per confrontare nomi scritti in modi diversi."""
    text = unicodedata.normalize("NFKD", text.lower())
    return " ".join("".join(c for c in text if not unicodedata.combining(c)).split())


@dataclass(frozen=True)
class Contact:
    name: str
    id: str
    source: str          # "apple" o l'etichetta dell'importazione ("Google")

    @property
    def key(self) -> str:
        return normalize_name(self.name)
