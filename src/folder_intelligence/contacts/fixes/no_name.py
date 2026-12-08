"""Un contatto con un numero o un'email ma senza nome: non si indovina chi è, si mostra per
dargli un nome in Contatti o eliminarlo (l'eliminazione la scegli tu)."""

from __future__ import annotations

from ..card import Card
from .card_fix import CardFix


class NoName:
    kind = "no_name"

    def check(self, card: Card) -> CardFix | None:
        return CardFix(self.kind, card, None) if not card.name and not card.is_empty else None
