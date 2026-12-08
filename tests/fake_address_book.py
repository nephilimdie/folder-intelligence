"""Una rubrica in memoria al posto dei Contatti del Mac, per i test."""

import json
from dataclasses import asdict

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
        return json.dumps([asdict(self.items[i]) for i in ids if i in self.items]).encode()

    def restore(self, snapshot):
        saved = [Card(**{**d, "phones": tuple(d["phones"]), "emails": tuple(d["emails"])}) for d in json.loads(snapshot)]
        for card in saved:   # still there: back in place; deleted: made again with its id
            self.items[card.id] = card
        return len(saved)

    def export_vcard(self):
        return b"".join(b"BEGIN:VCARD\nFN:" + c.name.encode() + b"\nEND:VCARD\n" for c in self.cards())
