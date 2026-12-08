"""Tutti i contatti, da tutte le fonti, senza doppioni: la prima fonte vince (i Contatti del Mac,
che si possono aprire e restano aggiornati, prima di quelli importati)."""

from __future__ import annotations

from .contact import Contact
from .contact_source import ContactSource


class ContactBook:
    def __init__(self, sources: list[ContactSource]) -> None:
        self.sources = sources

    def contacts(self) -> list[Contact]:
        seen: set[str] = set()
        out: list[Contact] = []
        for source in self.sources:
            for contact in source.contacts():
                if contact.key and contact.key not in seen:
                    seen.add(contact.key)
                    out.append(contact)
        return out
