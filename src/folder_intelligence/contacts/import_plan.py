"""Importare un'esportazione (es. Google Contatti) nella rubrica del Mac senza creare doppioni:
chi c'è già viene completato con i numeri e le email che mancano, gli altri si aggiungono."""

from __future__ import annotations

from dataclasses import dataclass

from .card import Card
from .phone import phone_key


@dataclass(frozen=True)
class ImportStep:
    card: Card                 # come arriva dal file
    target: Card | None        # il contatto del Mac che è la stessa persona (None: nuovo)
    result: Card               # il contatto dopo l'importazione

    @property
    def changes(self) -> bool:
        return self.target is None or self.result != self.target

    def to_dict(self) -> dict:
        return {"card": self.card.to_dict(), "target": self.target.to_dict() if self.target else None,
                "result": self.result.to_dict()}


def plan_import(incoming: list[Card], existing: list[Card]) -> list[ImportStep]:
    """Un passo per ogni contatto del file che aggiunge qualcosa; quelli già identici si saltano."""
    by_phone: dict[str, Card] = {}
    by_email: dict[str, Card] = {}
    by_name: dict[str, Card] = {}
    for c in existing:   # la prima volta che compare vince: sempre lo stesso contatto
        for p in c.phones:
            if phone_key(p):
                by_phone.setdefault(phone_key(p), c)
        for e in c.emails:
            by_email.setdefault(e.lower(), c)
        if len(c.name_key.split()) >= 2:
            by_name.setdefault(c.name_key, c)
    steps = []
    for card in incoming:
        target = (next((by_phone[k] for p in card.phones if (k := phone_key(p)) in by_phone), None)
                  or next((by_email[e.lower()] for e in card.emails if e.lower() in by_email), None)
                  or by_name.get(card.name_key))
        if target is None:
            step = ImportStep(card, None, card)
        else:
            step = ImportStep(card, target, _complete(target, card))
        if step.changes:
            steps.append(step)
    return steps


def _complete(target: Card, card: Card) -> Card:
    """Il contatto del Mac resta com'è (nome compreso); si aggiungono solo i numeri e le email nuovi."""
    phones = list(target.phones) + [p for p in card.phones
                                    if phone_key(p) not in {phone_key(q) for q in target.phones}]
    emails = list(target.emails) + [e for e in card.emails if e.lower() not in {f.lower() for f in target.emails}]
    named = {} if target.name else {"given": card.given, "family": card.family}
    return target.with_changes(phones=tuple(phones), emails=tuple(emails), **named)
