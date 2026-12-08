"""Riordinare la rubrica del Mac (facciata): cosa c'è da fare (doppioni, contatti da sistemare,
foto dai volti, importazioni) e farlo quando lo chiedi, sempre in modo reversibile."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .address_book import AddressBook
from .card import Card
from .card_diff import CardDiff
from .contact_changes import ContactChanges
from .duplicate_finder import find_duplicates
from .fixes import find_fixes, fix_card
from .ignored_duplicates import IgnoredDuplicates
from .import_plan import plan_import
from .restore_plan import plan_restore
from .vcard_reader import read_vcard_cards

PHOTO_SIDE = 512


class AddressBookService:
    def __init__(self, book: AddressBook, people: Any = None, changes: ContactChanges | None = None,
                 ignored: IgnoredDuplicates | None = None) -> None:
        self.book = book
        self.people = people
        self.changes = changes or ContactChanges(book)
        self.ignored = ignored or IgnoredDuplicates()

    # ------------------------------------------------------------ cosa c'è da fare
    def scan(self) -> dict[str, Any]:
        if not self.book.available():
            return {"available": False, "status": getattr(self.book, "status", lambda: None)()}
        self.changes.backups.ensure_today()
        cards = self.book.cards()
        return {"available": True, "total": len(cards), "cards": [c.to_dict() for c in cards],
                "duplicates": [g.to_dict() for g in find_duplicates(cards, self.ignored.keys())],
                "fixes": [f.to_dict() for f in find_fixes(cards)],
                "photos": self.photo_proposals(cards)}

    def photo_proposals(self, cards: list[Card]) -> list[dict[str, Any]]:
        """Chi ha un nome in Persone, è collegato a un contatto del Mac e quel contatto non ha foto."""
        if self.people is None or not getattr(self.people, "enabled", False):
            return []
        by_id = {c.id: c for c in cards}
        return [{"person": p.id, "contact": p.contact, "name": by_id[p.contact].name, "photos": p.photos}
                for p in self.people.people()
                if p.contact in by_id and not by_id[p.contact].has_image and not p.kind.is_pet]

    # ------------------------------------------------------------ modifiche (reversibili)
    def merge(self, keys: list[str]) -> str | None:
        """Unisce i gruppi scelti in un'unica modifica: un solo Annulla li rimette tutti."""
        wanted = set(keys)
        groups = [g for g in find_duplicates(self.book.cards(), self.ignored.keys()) if g.key in wanted]
        if not groups:
            return None

        def change() -> list[str]:
            for g in groups:
                others = [c.id for c in g.cards if c.id != g.merged.id]
                self.book.update(g.merged)
                self.book.absorb(g.merged.id, others)
                self.book.delete(others)
            return []

        diffs = []
        for g in groups:
            kept = next(c for c in g.cards if c.id == g.merged.id)
            diffs.append(CardDiff(kept, g.merged))
            diffs += [CardDiff(c, None, merged_into=g.merged.label) for c in g.cards if c.id != g.merged.id]
        return self.changes.apply("merge", diffs, [i for g in groups for i in g.ids], change)

    def ignore(self, key: str) -> None:
        self.ignored.add(key)

    def fix(self, ids: list[str], kinds: list[str]) -> str | None:
        cards = [c for c in self.book.cards() if c.id in set(ids)]
        results = [(c, fix_card(c, set(kinds))) for c in cards]
        results = [(c, r) for c, r in results if r != c]
        if not results:
            return None

        def change() -> list[str]:
            self.book.delete([c.id for c, r in results if r is None])
            for _c, r in results:
                if r is not None:
                    self.book.update(r)
            return []

        return self.changes.apply("fix", [CardDiff(c, r) for c, r in results], [c.id for c, _r in results], change)

    def set_photo(self, person_id: int) -> str:
        from ..people.face_portrait import face_jpeg

        person = next(p for p in self.people.people() if p.id == person_id)
        samples = self.people.repository.person_samples(person.id)
        jpeg = face_jpeg(samples[0], PHOTO_SIDE, margin=0.6) if samples else None
        if not jpeg or not person.contact:
            raise ValueError("no face to use")

        def change() -> list[str]:
            self.book.set_image(person.contact, jpeg)
            return []

        card = next((c for c in self.book.cards() if c.id == person.contact), None)
        diffs = [CardDiff(card, card.with_changes(has_image=True))] if card else []
        return self.changes.apply("photo", diffs, [person.contact], change)

    def import_plan(self, file: Path) -> list[dict[str, Any]]:
        return [s.to_dict() for s in plan_import(self._read(file), self.book.cards())]

    def import_file(self, file: Path) -> str | None:
        steps = plan_import(self._read(file), self.book.cards())
        if not steps:
            return None
        updated = [s for s in steps if s.target is not None]

        def change() -> list[str]:
            for s in updated:
                self.book.update(s.result)
            return [self.book.add(s.card) for s in steps if s.target is None]

        diffs = [CardDiff(s.target, s.result) for s in steps]
        return self.changes.apply("import", diffs, [s.target.id for s in updated], change)

    # ------------------------------------------------------------ copie complete
    def backups(self) -> list[dict[str, Any]]:
        return self.changes.backups.list()

    def restore_plan(self, name: str) -> dict[str, Any]:
        return plan_restore(self.changes.backups.load(name), self.book.cards()).to_dict()

    def restore_backup(self, name: str) -> str | None:
        """Rimette la rubrica com'era nella copia (senza eliminare chi è arrivato dopo); annullabile."""
        import json

        plan = plan_restore(self.changes.backups.load(name), self.book.cards())
        if not plan.items:
            return None
        return self.changes.apply("restore", plan.diffs(), [i["card"]["id"] for i in plan.changed],
                                  lambda: self.book.restore(json.dumps(plan.items).encode()))

    def export_backup(self, name: str, file: Path) -> int:
        """Una copia come file .vcf, da aprire con Contatti anche senza questa app."""
        import base64

        items = self.changes.backups.load(name)
        file.write_bytes(b"".join(base64.b64decode(i["vcard"]) for i in items))
        return len(items)

    def undo(self, op_id: str) -> int:
        return self.changes.undo(op_id)

    def export(self, file: Path) -> int:
        data = self.book.export_vcard()
        file.write_bytes(data)
        return data.count(b"BEGIN:VCARD")

    @staticmethod
    def _read(file: Path) -> list[Card]:
        return read_vcard_cards(file.read_text(encoding="utf-8", errors="replace"))
