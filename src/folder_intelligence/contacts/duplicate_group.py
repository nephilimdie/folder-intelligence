"""La stessa persona salvata più volte (DTO): i contatti, perché sembrano uguali, e come diventerebbero."""

from __future__ import annotations

from dataclasses import dataclass

from .card import Card


@dataclass(frozen=True)
class DuplicateGroup:
    cards: tuple[Card, ...]
    reason: str            # "phone" | "email" | "name": la prova più forte trovata
    merged: Card           # il risultato dell'unione (con l'id del contatto che resta)

    @property
    def ids(self) -> list[str]:
        return [c.id for c in self.cards]

    @property
    def key(self) -> str:
        """Identifica il gruppo per "non sono la stessa persona"."""
        return "|".join(sorted(self.ids))

    def to_dict(self) -> dict:
        return {"key": self.key, "reason": self.reason, "cards": [c.to_dict() for c in self.cards],
                "merged": self.merged.to_dict()}
