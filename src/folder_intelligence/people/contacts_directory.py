"""Nomi dai Contatti del Mac, per collegare una persona delle foto a un contatto.

Al primo uso macOS chiede il permesso di leggere i Contatti; se lo neghi si usa il nome che scrivi.
Si leggono solo nome, cognome e soprannome.
"""

from __future__ import annotations

import difflib
import threading
import unicodedata

ACCESS_TIMEOUT = 60


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return " ".join("".join(c for c in text if not unicodedata.combining(c)).split())


class ContactsDirectory:
    def __init__(self) -> None:
        self._cache: list[tuple[str, str]] | None = None

    def contacts(self) -> list[tuple[str, str]]:
        """[(nome completo, identificativo)]; [] se non disponibili o permesso negato."""
        if self._cache is None:
            try:
                self._cache = self._load()
            except Exception:
                self._cache = []
        return self._cache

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

    @staticmethod
    def _load() -> list[tuple[str, str]]:
        import Contacts

        store = Contacts.CNContactStore.alloc().init()
        done, granted = threading.Event(), []

        def answered(ok, _error) -> None:
            granted.append(bool(ok))
            done.set()

        store.requestAccessForEntityType_completionHandler_(Contacts.CNEntityTypeContacts, answered)
        if not done.wait(ACCESS_TIMEOUT) or not granted[0]:
            return []
        keys = [Contacts.CNContactGivenNameKey, Contacts.CNContactFamilyNameKey, Contacts.CNContactNicknameKey,
                Contacts.CNContactIdentifierKey]
        request = Contacts.CNContactFetchRequest.alloc().initWithKeysToFetch_(keys)
        found: list[tuple[str, str]] = []

        def collect(contact, _stop) -> None:
            full = " ".join(p for p in (str(contact.givenName()), str(contact.familyName())) if p).strip()
            name = full or str(contact.nickname() or "")
            if name:
                found.append((name, str(contact.identifier())))

        store.enumerateContactsWithFetchRequest_error_usingBlock_(request, None, collect)
        return found
