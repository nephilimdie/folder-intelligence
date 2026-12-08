"""Spazi in più nel nome (" Mario  Rossi "): si tolgono."""

from __future__ import annotations

from ..card import Card
from .card_fix import CardFix


def tidy(text: str) -> str:
    return " ".join(text.split())


class ExtraSpaces:
    kind = "spaces"

    def check(self, card: Card) -> CardFix | None:
        fixed = card.with_changes(given=tidy(card.given), family=tidy(card.family), nickname=tidy(card.nickname))
        return CardFix(self.kind, card, fixed) if fixed != card else None
