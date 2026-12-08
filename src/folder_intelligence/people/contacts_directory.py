"""Nomi dai contatti (quelli del Mac e quelli importati), per collegare una persona delle foto a
un contatto. Se non ce n'è nessuno si usa il nome che scrivi."""

from __future__ import annotations

import difflib

from ..contacts import ContactBook, ImportedContacts, normalize_name as _norm
from ..contacts.apple_contacts import AppleContacts


class ContactsDirectory:
    def __init__(self, book: ContactBook | None = None) -> None:
        self.book = book or ContactBook([AppleContacts(), ImportedContacts()])
        self._cache: list[tuple[str, str]] | None = None

    def contacts(self) -> list[tuple[str, str]]:
        """[(nome completo, identificativo)]; [] se non disponibili o permesso negato."""
        if self._cache is None:
            try:
                self._cache = [(c.name, c.id) for c in self.book.contacts()]
            except Exception:
                self._cache = []
        return self._cache

    def forget_cache(self) -> None:
        """Dopo un'importazione: la prossima ricerca rilegge le fonti."""
        self._cache = None

    def match(self, name: str) -> tuple[str, str] | None:
        """Il contatto che corrisponde al nome scritto: uguale, unico che lo contiene, o molto simile."""
        wanted = _norm(name)
        if not wanted:
            return None
        items = self.contacts()
        exact = [c for c in items if _norm(c[0]) == wanted]
        if exact:
            return exact[0]
        partial = [c for c in items if wanted in _norm(c[0]).split() or _norm(c[0]).startswith(wanted + " ")]
        if len(partial) == 1:
            return partial[0]
        close = difflib.get_close_matches(wanted, [_norm(c[0]) for c in items], n=1, cutoff=0.85)
        return next((c for c in items if close and _norm(c[0]) == close[0]), None)
