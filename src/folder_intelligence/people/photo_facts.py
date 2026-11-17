"""Cosa c'è in una foto, senza modelli di linguaggio (DTO): quante persone, animali, scena."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .scene_labels import to_italian


@dataclass(frozen=True)
class PhotoFacts:
    people: int = 0                                  # persone visibili (corpi o volti)
    faces: int = 0                                   # volti abbastanza grandi da riconoscere
    animals: tuple[str, ...] = field(default_factory=tuple)   # "cat", "dog"
    labels: tuple[str, ...] = field(default_factory=tuple)    # scena: "beach", "food"… (inglese)

    def search_terms(self) -> list[str]:
        """Parole per la ricerca, in italiano e in inglese ("spiaggia", "beach")."""
        words = [to_italian(a) for a in self.animals] + list(self.animals)
        words += [w for label in self.labels for w in (to_italian(label), label)]
        if self.animals:
            words += ["animale", "animali", "animal"]
        if self.people:
            words += ["persone", "people"]
        return list(dict.fromkeys(w.lower() for w in words))

    def to_dict(self) -> dict[str, Any]:
        return {"people": self.people, "faces": self.faces, "animals": list(self.animals), "labels": list(self.labels)}

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "PhotoFacts":
        data = data or {}
        return cls(int(data.get("people") or 0), int(data.get("faces") or 0), tuple(data.get("animals") or ()),
                   tuple(data.get("labels") or ()))
