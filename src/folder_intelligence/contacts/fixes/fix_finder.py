"""Tutte le correzioni proposte per la rubrica, regola per regola."""

from __future__ import annotations

from ..card import Card
from .card_fix import CardFix
from .empty_card import EmptyCard
from .extra_spaces import ExtraSpaces
from .garbled_name import GarbledName
from .missing_prefix import MissingPrefix
from .no_name import NoName
from .shouting_name import ShoutingName

FIX_RULES = (EmptyCard(), NoName(), GarbledName(), ExtraSpaces(), ShoutingName(), MissingPrefix())


def find_fixes(cards: list[Card], rules=FIX_RULES) -> list[CardFix]:
    return [fix for card in cards for rule in rules if (fix := rule.check(card)) is not None]


def fix_card(card: Card, kinds: set[str], rules=FIX_RULES) -> Card | None:
    """Il contatto con le correzioni scelte applicate una dopo l'altra; None se va eliminato."""
    for rule in rules:
        if rule.kind in kinds and (fix := rule.check(card)) is not None:
            if fix.after is None:
                return None
            card = fix.after
    return card
