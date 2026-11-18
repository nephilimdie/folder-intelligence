"""Cosa c'è in una foto, senza modelli di linguaggio (DTO): quante persone, animali, scena."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .scene_labels import translations
from .. import vocab


@dataclass(frozen=True)
class PhotoFacts:
    people: int = 0                                  # persone visibili (corpi o volti)
    faces: int = 0                                   # volti abbastanza grandi da riconoscere
    animals: tuple[str, ...] = field(default_factory=tuple)   # "cat", "dog"
    labels: tuple[str, ...] = field(default_factory=tuple)    # scena: "beach", "food"… (inglese)

    def search_terms(self) -> list[str]:
        """Parole per la ricerca in ogni lingua ("spiaggia", "beach")."""
        words = [w for name in (*self.animals, *self.labels) for w in translations(name)]
        if self.animals:
            words += vocab.words("scene.animals")
        if self.people:
            words += vocab.words("scene.people")
        return list(dict.fromkeys(w.lower() for w in words))

    def to_dict(self) -> dict[str, Any]:
        return {"people": self.people, "faces": self.faces, "animals": list(self.animals), "labels": list(self.labels)}

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "PhotoFacts":
        data = data or {}
        return cls(int(data.get("people") or 0), int(data.get("faces") or 0), tuple(data.get("animals") or ()),
                   tuple(data.get("labels") or ()))
