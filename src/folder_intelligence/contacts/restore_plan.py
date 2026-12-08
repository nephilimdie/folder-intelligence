"""Cosa cambierebbe rimettendo la rubrica com'era in una copia: chi era stato eliminato torna, chi
è stato cambiato torna com'era. Chi è stato aggiunto dopo resta: il ripristino non elimina nessuno."""

from __future__ import annotations

from dataclasses import dataclass

from .card import Card
from .card_diff import CardDiff
from .phone import phone_key


@dataclass(frozen=True)
class RestorePlan:
    back: list[dict]          # le voci della copia da ricreare
    changed: list[dict]       # le voci della copia da rimettere sul contatto che c'è ancora
    current: dict[str, Card]
    added_since: int

    @property
    def items(self) -> list[dict]:
        return self.back + self.changed

    def diffs(self) -> list[CardDiff]:
        return [CardDiff(self.current.get(i["card"]["id"]), Card.from_dict(i["card"])) for i in self.items]

    def to_dict(self) -> dict:
        return {"back": [i["card"] for i in self.back],
                "changed": [{"before": self.current[i["card"]["id"]].to_dict(), "after": i["card"]}
                            for i in self.changed],
                "added_since": self.added_since}


def plan_restore(saved: list[dict], cards: list[Card]) -> RestorePlan:
    current = {c.id: c for c in cards}
    same = {_fingerprint(c) for c in cards}
    back, changed = [], []
    for item in saved:
        card = Card.from_dict(item["card"])
        if card.id in current:
            if current[card.id] != card:
                changed.append(item)
        elif _fingerprint(card) not in same:   # already made again (e.g. by an undo): not twice
            back.append(item)
    ids = {i["card"]["id"] for i in saved}
    return RestorePlan(back, changed, current, sum(1 for c in cards if c.id not in ids))


def _fingerprint(card: Card) -> tuple:
    return (card.name.lower(), tuple(sorted(phone_key(p) or p for p in card.phones)),
            tuple(sorted(e.lower() for e in card.emails)))
