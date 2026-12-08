"""Trova la stessa persona salvata più volte: stesso numero, stessa email, o stesso nome e cognome
(anche invertiti, "Rossi Mario"). Un nome da solo ("Marco") non basta: troppe persone lo condividono."""

from __future__ import annotations

from .card import Card
from .card_merge import merge_cards
from .duplicate_group import DuplicateGroup
from .phone import phone_key

STRENGTH = {"phone": 3, "email": 2, "name": 1}


def find_duplicates(cards: list[Card], ignored: set[str] = frozenset()) -> list[DuplicateGroup]:
    parent = {c.id: c.id for c in cards}
    reason: dict[str, str] = {}

    def root(i: str) -> str:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for kind, keys_of in (("phone", lambda c: {phone_key(p) for p in c.phones} - {""}),
                          ("email", lambda c: {e.strip().lower() for e in c.emails} - {""}),
                          ("name", lambda c: {c.name_key} if len(c.name_key.split()) >= 2 else set())):
        first: dict[str, str] = {}
        for card in cards:
            for key in keys_of(card):
                if key not in first:
                    first[key] = card.id
                    continue
                a, b = root(first[key]), root(card.id)
                if a != b:
                    parent[b] = a
                    reason[a] = max(reason.get(a, kind), reason.pop(b, kind), kind, key=STRENGTH.get)
    groups: dict[str, list[Card]] = {}
    for card in cards:
        groups.setdefault(root(card.id), []).append(card)
    out = [DuplicateGroup(tuple(g), reason.get(r, "name"), merge_cards(g)) for r, g in groups.items() if len(g) > 1]
    out = [g for g in out if g.key not in ignored]
    return sorted(out, key=lambda g: (-STRENGTH[g.reason], g.merged.name.lower()))
