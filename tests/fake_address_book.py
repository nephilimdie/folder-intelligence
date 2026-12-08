"""Una rubrica in memoria al posto dei Contatti del Mac, per i test."""

import base64
import json

from folder_intelligence.contacts.card import Card


class FakeAddressBook:
    def __init__(self, *cards):
        self.items = {c.id: c for c in cards}
        self.images = {}
        self.next = 0
        self.absorbed = []

    def available(self):
        return True

    def cards(self):
        return list(self.items.values())

    def update(self, card):
        assert card.id in self.items
        self.items[card.id] = card

    def add(self, card):
        self.next += 1
        new = card.with_changes(id=f"new-{self.next}")
        self.items[new.id] = new
        return new.id

    def delete(self, ids):
        for i in ids:
            del self.items[i]

    def set_image(self, card_id, jpeg):
        self.images[card_id] = jpeg
        self.items[card_id] = self.items[card_id].with_changes(has_image=True)

    def absorb(self, keep_id, other_ids):
        self.absorbed.append((keep_id, list(other_ids)))

    def snapshot(self, ids):
        return json.dumps([self._item(self.items[i]) for i in ids if i in self.items]).encode()

    def snapshot_all(self):
        return self.snapshot(list(self.items))

    def restore(self, snapshot):
        """Like the Mac: still there → back in place; deleted → made again with a new id."""
        created = []
        for item in json.loads(snapshot):
            card = Card.from_dict(item["card"])
            if card.id in self.items:
                self.items[card.id] = card
            else:
                created.append(self.add(card))
        return created

    @staticmethod
    def _item(card):
        vcard = base64.b64encode(f"BEGIN:VCARD\nFN:{card.name}\nEND:VCARD\n".encode()).decode()
        return {"card": card.to_dict(), "container": None, "vcard": vcard, "image": None}

    def export_vcard(self):
        return b"".join(b"BEGIN:VCARD\nFN:" + c.name.encode() + b"\nEND:VCARD\n" for c in self.cards())
