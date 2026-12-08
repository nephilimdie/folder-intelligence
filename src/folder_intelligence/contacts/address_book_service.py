"""Riordinare la rubrica del Mac (facciata): cosa c'è da fare (doppioni, contatti da sistemare,
foto dai volti, importazioni) e farlo quando lo chiedi, sempre in modo reversibile."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .address_book import AddressBook
from .card import Card
from .contact_changes import ContactChanges
from .duplicate_finder import find_duplicates
from .fixes import find_fixes, fix_card
from .ignored_duplicates import IgnoredDuplicates
from .import_plan import plan_import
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
            return {"available": False}
        cards = self.book.cards()
        return {"available": True, "total": len(cards),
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

        lines = [(" + ".join(c.name or "—" for c in g.cards), g.merged.name) for g in groups]
        return self.changes.apply("merge", lines, [i for g in groups for i in g.ids], change)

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

        lines = [(c.name or ", ".join(c.phones + c.emails) or "—", r.name if r else "") for c, r in results]
        return self.changes.apply("fix", lines, [c.id for c, _r in results], change)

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

        return self.changes.apply("photo", [(person.name, person.name)], [person.contact], change)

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

        lines = [(s.card.name, s.result.name) for s in steps]
        return self.changes.apply("import", lines, [s.target.id for s in updated], change)

    def undo(self, op_id: str) -> int:
        return self.changes.undo(op_id)

    def export(self, file: Path) -> int:
        data = self.book.export_vcard()
        file.write_bytes(data)
        return data.count(b"BEGIN:VCARD")

    @staticmethod
    def _read(file: Path) -> list[Card]:
        return read_vcard_cards(file.read_text(encoding="utf-8", errors="replace"))
