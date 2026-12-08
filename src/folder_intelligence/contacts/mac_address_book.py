"""I Contatti del Mac (repository) attraverso il framework Contacts di macOS.

Si legge e si scrive solo quando lo chiedi dall'app; macOS ha già chiesto il permesso all'app.
Le copie (`snapshot`) contengono dati, vCard, foto e account: annullando, chi c'è ancora torna
com'era sul posto (gruppi e collegamenti restano), chi era stato eliminato si ricrea nel suo account.
Le note dei contatti non sono leggibili da app di terze parti e non entrano nelle copie."""

from __future__ import annotations

import base64
import json

from .card import Card
from .phone import phone_key


# what a merge brings over from the doubles to the contact that stays: (key, property)
_LISTS = (("CNContactPostalAddressesKey", "postalAddresses"), ("CNContactUrlAddressesKey", "urlAddresses"),
          ("CNContactSocialProfilesKey", "socialProfiles"),
          ("CNContactInstantMessageAddressesKey", "instantMessageAddresses"),
          ("CNContactRelationsKey", "contactRelations"), ("CNContactDatesKey", "dates"))
_SINGLES = (("CNContactBirthdayKey", "birthday"), ("CNContactJobTitleKey", "jobTitle"),
            ("CNContactDepartmentNameKey", "departmentName"))


def _setter(prop: str) -> str:
    return "set" + prop[0].upper() + prop[1:] + "_"

class MacAddressBook:
    def __init__(self) -> None:
        import Contacts

        self.cn = Contacts
        self.store = Contacts.CNContactStore.alloc().init()

    # ------------------------------------------------------------ lettura
    def status(self) -> int:
        """0 non ancora chiesto, 1 limitato dal sistema, 2 negato, 3 consentito."""
        return int(self.cn.CNContactStore.authorizationStatusForEntityType_(self.cn.CNEntityTypeContacts))

    def available(self) -> bool:
        return self.status() == self.cn.CNAuthorizationStatusAuthorized

    def cards(self) -> list[Card]:
        found: list[Card] = []
        request = self.cn.CNContactFetchRequest.alloc().initWithKeysToFetch_(self._keys())
        self.store.enumerateContactsWithFetchRequest_error_usingBlock_(
            request, None, lambda c, _stop: found.append(self._card(c)))
        return found

    # ------------------------------------------------------------ scrittura
    def update(self, card: Card) -> None:
        contact = self._mutable(card.id)
        contact.setGivenName_(card.given)
        contact.setFamilyName_(card.family)
        contact.setNickname_(card.nickname)
        contact.setOrganizationName_(card.org)
        contact.setPhoneNumbers_(self._phones(card.phones, contact.phoneNumbers()))
        contact.setEmailAddresses_(self._emails(card.emails, contact.emailAddresses()))
        request = self.cn.CNSaveRequest.alloc().init()
        request.updateContact_(contact)
        self._save(request)

    def add(self, card: Card) -> str:
        contact = self.cn.CNMutableContact.alloc().init()
        contact.setGivenName_(card.given)
        contact.setFamilyName_(card.family)
        contact.setNickname_(card.nickname)
        contact.setOrganizationName_(card.org)
        contact.setPhoneNumbers_(self._phones(card.phones, []))
        contact.setEmailAddresses_(self._emails(card.emails, []))
        request = self.cn.CNSaveRequest.alloc().init()
        request.addContact_toContainerWithIdentifier_(contact, None)
        self._save(request)
        return str(contact.identifier())

    def delete(self, ids: list[str]) -> None:
        request = self.cn.CNSaveRequest.alloc().init()
        for card_id in ids:
            request.deleteContact_(self._mutable(card_id))
        if ids:
            self._save(request)

    def set_image(self, card_id: str, jpeg: bytes) -> None:
        from Foundation import NSData

        contact = self._mutable(card_id)
        contact.setImageData_(NSData.dataWithBytes_length_(jpeg, len(jpeg)))
        request = self.cn.CNSaveRequest.alloc().init()
        request.updateContact_(contact)
        self._save(request)

    # ------------------------------------------------------------ copie
    def absorb(self, keep_id: str, other_ids: list[str]) -> None:
        keys = [getattr(self.cn, k) for k, _p in (*_LISTS, *_SINGLES)] + [self.cn.CNContactImageDataKey]
        keep = self._fetch(keep_id, keys)
        others = [c for c in (self._fetch(i, keys) for i in other_ids) if c is not None]
        if keep is None or not others:
            return
        contact = keep.mutableCopy()
        for _key, prop in _LISTS:
            values = list(getattr(contact, prop)())
            for other in others:
                values += [v for v in getattr(other, prop)() if not any(v.value() == w.value() for w in values)]
            getattr(contact, _setter(prop))(values)
        for _key, prop in _SINGLES:
            if not getattr(contact, prop)():
                found = next((getattr(o, prop)() for o in others if getattr(o, prop)()), None)
                if found:
                    getattr(contact, _setter(prop))(found)
        if not contact.imageData():
            image = next((o.imageData() for o in others if o.imageData()), None)
            if image:
                contact.setImageData_(image)
        request = self.cn.CNSaveRequest.alloc().init()
        request.updateContact_(contact)
        self._save(request)

    def snapshot(self, ids: list[str]) -> bytes:
        contacts = [self._fetch(i, [*self._keys(), *self._vcard_keys()]) for i in ids]
        return self._pack([c for c in contacts if c is not None])

    def snapshot_all(self) -> bytes:
        contacts: list = []
        request = self.cn.CNContactFetchRequest.alloc().initWithKeysToFetch_([*self._keys(), *self._vcard_keys()])
        self.store.enumerateContactsWithFetchRequest_error_usingBlock_(request, None, lambda c, _s: contacts.append(c))
        return self._pack(contacts)

    def _pack(self, contacts: list) -> bytes:
        containers = self._containers()
        saved = []
        for contact in contacts:
            data, _err = self.cn.CNContactVCardSerialization.dataWithContacts_error_([contact], None)
            image = contact.imageData()
            card_id = str(contact.identifier())
            saved.append({"card": self._card(contact).to_dict(),
                          "container": containers.get(card_id) or self._container(card_id),
                          "vcard": base64.b64encode(bytes(data or b"")).decode(),
                          "image": base64.b64encode(bytes(image)).decode() if image else None})
        return json.dumps(saved).encode()

    def _containers(self) -> dict[str, str]:
        """Contatto → account (iCloud, Google, sul Mac), letto una volta per tutta la rubrica."""
        out: dict[str, str] = {}
        found, _err = self.store.containersMatchingPredicate_error_(None, None)
        for container in found or []:
            cid = str(container.identifier())
            predicate = self.cn.CNContact.predicateForContactsInContainerWithIdentifier_(cid)
            members, _e = self.store.unifiedContactsMatchingPredicate_keysToFetch_error_(
                predicate, [self.cn.CNContactIdentifierKey], None)
            out.update({str(m.identifier()): cid for m in members or []})
        return out

    def restore(self, snapshot: bytes) -> list[str]:
        from Foundation import NSData

        created: list[str] = []
        for item in json.loads(snapshot):
            d = item["card"]
            card = Card(id=d["id"], given=d["given"], family=d["family"], nickname=d["nickname"], org=d["org"],
                        phones=tuple(d["phones"]), emails=tuple(d["emails"]))
            image = base64.b64decode(item["image"]) if item.get("image") else None
            if self._fetch(card.id, self._keys()) is not None:     # still there: back as it was, in place
                self.update(card)
                contact = self._mutable(card.id)
                contact.setImageData_(NSData.dataWithBytes_length_(image, len(image)) if image else None)
                request = self.cn.CNSaveRequest.alloc().init()
                request.updateContact_(contact)
            else:                                                   # deleted: made again, in its account
                raw = base64.b64decode(item["vcard"])
                contacts, _err = self.cn.CNContactVCardSerialization.contactsWithData_error_(
                    NSData.dataWithBytes_length_(raw, len(raw)), None)
                if not contacts:
                    continue
                contact = contacts[0].mutableCopy()
                if image:
                    contact.setImageData_(NSData.dataWithBytes_length_(image, len(image)))
                request = self.cn.CNSaveRequest.alloc().init()
                request.addContact_toContainerWithIdentifier_(contact, item.get("container"))
            self._save(request)
            if str(contact.identifier()) != card.id:
                created.append(str(contact.identifier()))
        return created

    def export_vcard(self) -> bytes:
        contacts: list = []
        request = self.cn.CNContactFetchRequest.alloc().initWithKeysToFetch_(self._vcard_keys())
        self.store.enumerateContactsWithFetchRequest_error_usingBlock_(request, None, lambda c, _s: contacts.append(c))
        data, _err = self.cn.CNContactVCardSerialization.dataWithContacts_error_(contacts, None)
        return bytes(data or b"")

    # ------------------------------------------------------------ dettagli
    def _keys(self) -> list:
        cn = self.cn
        return [cn.CNContactIdentifierKey, cn.CNContactGivenNameKey, cn.CNContactFamilyNameKey,
                cn.CNContactNicknameKey, cn.CNContactOrganizationNameKey, cn.CNContactPhoneNumbersKey,
                cn.CNContactEmailAddressesKey, cn.CNContactImageDataAvailableKey]

    def _vcard_keys(self) -> list:
        return [self.cn.CNContactVCardSerialization.descriptorForRequiredKeys(), self.cn.CNContactImageDataKey]

    def _fetch(self, card_id: str, keys: list):
        contact, _err = self.store.unifiedContactWithIdentifier_keysToFetch_error_(card_id, keys, None)
        return contact

    def _container(self, card_id: str) -> str | None:
        predicate = self.cn.CNContainer.predicateForContainerOfContactWithIdentifier_(card_id)
        found, _err = self.store.containersMatchingPredicate_error_(predicate, None)
        return str(found[0].identifier()) if found else None

    def _mutable(self, card_id: str):
        contact = self._fetch(card_id, [*self._keys(), self.cn.CNContactImageDataKey])   # the photo too: it can be set
        if contact is None:
            raise LookupError(f"contact not found: {card_id}")
        return contact.mutableCopy()

    def _save(self, request) -> None:
        ok, error = self.store.executeSaveRequest_error_(request, None)
        if not ok:
            raise RuntimeError(str(error.localizedDescription()) if error else "contacts not saved")

    @staticmethod
    def _card(c) -> Card:
        return Card(id=str(c.identifier()), given=str(c.givenName() or ""), family=str(c.familyName() or ""),
                    nickname=str(c.nickname() or ""), org=str(c.organizationName() or ""),
                    phones=tuple(str(v.value().stringValue()) for v in c.phoneNumbers()),
                    emails=tuple(str(v.value()) for v in c.emailAddresses()),
                    has_image=bool(c.imageDataAvailable()))

    def _phones(self, numbers: tuple[str, ...], existing) -> list:
        """I numeri come etichette di Contatti, tenendo l'etichetta (cellulare, casa…) che avevano."""
        labels = {phone_key(str(v.value().stringValue())): v.label() for v in existing}
        mobile = self.cn.CNLabelPhoneNumberMobile
        return [self.cn.CNLabeledValue.labeledValueWithLabel_value_(
                    labels.get(phone_key(n), mobile), self.cn.CNPhoneNumber.phoneNumberWithStringValue_(n))
                for n in numbers]

    def _emails(self, emails: tuple[str, ...], existing) -> list:
        labels = {str(v.value()).lower(): v.label() for v in existing}
        return [self.cn.CNLabeledValue.labeledValueWithLabel_value_(labels.get(e.lower(), self.cn.CNLabelHome), e)
                for e in emails]
