"""Nomi rovinati da una codifica sbagliata (testo UTF-8 letto come Mac Roman):
"≈ûebnem Kurtulu≈ü" → "Şebnem Kurtuluş". Si propone solo se la lettura corretta è testo valido."""

from __future__ import annotations

from ..card import Card
from .card_fix import CardFix

_SIGNS = set("≈√ƒ∫ÃÂ¬")


def repair(text: str) -> str:
    if not text or not _SIGNS.intersection(text):
        return text
    try:
        fixed = text.encode("mac_roman").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text
    return fixed if len(fixed) < len(text) else text


class GarbledName:
    kind = "garbled"

    def check(self, card: Card) -> CardFix | None:
        fixed = card.with_changes(given=repair(card.given), family=repair(card.family),
                                  nickname=repair(card.nickname), org=repair(card.org))
        return CardFix(self.kind, card, fixed) if fixed != card else None
