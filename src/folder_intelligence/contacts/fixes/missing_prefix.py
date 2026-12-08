"""Numeri italiani senza prefisso: "333 1234567" → "+39 333 1234567", così funzionano anche
all'estero, su WhatsApp e si riconoscono i doppioni."""

from __future__ import annotations

from ..card import Card
from ..phone import with_prefix
from .card_fix import CardFix


class MissingPrefix:
    kind = "prefix"

    def check(self, card: Card) -> CardFix | None:
        phones = tuple(with_prefix(p) or p for p in card.phones)
        return CardFix(self.kind, card, card.with_changes(phones=phones)) if phones != card.phones else None
