"""Una regola di pulizia (strategia): una correzione per il contatto, o None se va già bene."""

from __future__ import annotations

from typing import Protocol

from ..card import Card
from .card_fix import CardFix


class FixRule(Protocol):
    kind: str

    def check(self, card: Card) -> CardFix | None: ...
