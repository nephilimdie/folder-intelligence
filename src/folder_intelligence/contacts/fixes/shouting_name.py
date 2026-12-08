"""Nomi scritti TUTTO MAIUSCOLO o tutto minuscolo: "MARIO ROSSI" e "mario rossi" → "Mario Rossi".
Si guarda il nome intero: "Diego it" o "ido Lapidot" sono scritti apposta così e restano."""

from __future__ import annotations

from ..card import Card
from .card_fix import CardFix


def proper(text: str) -> str:
    """"d'amico" → "D'Amico", "de luca" → "De Luca"; lascia stare i nomi scritti già misti."""
    if not text or not text.isupper() and not text.islower():
        return text
    return " ".join("'".join(p[:1].upper() + p[1:].lower() for p in w.split("'")) for w in text.split(" "))


class ShoutingName:
    kind = "caps"

    def check(self, card: Card) -> CardFix | None:
        whole = f"{card.given} {card.family}".strip()
        letters = [c for c in whole if c.isalpha()]
        if len(letters) < 2 or any(c.isdigit() for c in whole) or not (whole.isupper() or whole.islower()):
            return None
        given, family = proper(card.given), proper(card.family)
        return CardFix(self.kind, card, card.with_changes(given=given, family=family))
