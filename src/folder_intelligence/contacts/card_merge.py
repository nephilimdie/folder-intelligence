"""Unire contatti doppi in uno: resta il più completo, con tutti i numeri e le email degli altri."""

from __future__ import annotations

from .card import Card
from .phone import phone_key


def merge_cards(cards: list[Card]) -> Card:
    keep = max(cards, key=_completeness)
    named = max(cards, key=lambda c: (len(c.person_name.split()), len(c.person_name)))
    return keep.with_changes(
        given=named.given or keep.given, family=named.family or keep.family,
        nickname=keep.nickname or next((c.nickname for c in cards if c.nickname), ""),
        org=keep.org or next((c.org for c in cards if c.org), ""),
        phones=_union(keep, cards, "phones", phone_key),
        emails=_union(keep, cards, "emails", str.lower),
        has_image=any(c.has_image for c in cards))


def _completeness(card: Card) -> tuple:
    return (card.has_image, len(card.phones) + len(card.emails), len(card.person_name), bool(card.org))


def _union(keep: Card, cards: list[Card], attr: str, key) -> tuple[str, ...]:
    """Prima quelli del contatto che resta, poi quelli nuovi degli altri, senza ripetere lo stesso."""
    seen: set[str] = set()
    out = []
    for card in [keep, *[c for c in cards if c is not keep]]:
        for value in getattr(card, attr):
            k = key(value) or value
            if k not in seen:
                seen.add(k)
                out.append(value)
    return tuple(out)
