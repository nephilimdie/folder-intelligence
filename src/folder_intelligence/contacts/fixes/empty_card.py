"""Un contatto senza nome, telefono né email: non serve a niente, si propone di eliminarlo."""

from __future__ import annotations

from ..card import Card
from .card_fix import CardFix


class EmptyCard:
    kind = "empty"

    def check(self, card: Card) -> CardFix | None:
        return CardFix(self.kind, card, None) if card.is_empty else None
