"""I Contatti del Mac (iCloud, e Google/Exchange se aggiunti in Impostazioni › Account Internet).

Al primo uso macOS chiede il permesso; se lo neghi la fonte è vuota. Si leggono solo nome,
cognome, soprannome e azienda (per i contatti che hanno solo quella)."""

from __future__ import annotations

import threading

from .contact import Contact

ACCESS_TIMEOUT = 60


class AppleContacts:
    def contacts(self) -> list[Contact]:
        try:
            return self._load()
        except Exception:
            return []

    @staticmethod
    def _load() -> list[Contact]:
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
                Contacts.CNContactOrganizationNameKey, Contacts.CNContactIdentifierKey]
        request = Contacts.CNContactFetchRequest.alloc().initWithKeysToFetch_(keys)
        found: list[Contact] = []

        def collect(contact, _stop) -> None:
            full = " ".join(p for p in (str(contact.givenName()), str(contact.familyName())) if p).strip()
            name = full or str(contact.nickname() or "") or str(contact.organizationName() or "")
            if name:
                found.append(Contact(name=name, id=str(contact.identifier()), source="apple"))

        store.enumerateContactsWithFetchRequest_error_usingBlock_(request, None, collect)
        return found
