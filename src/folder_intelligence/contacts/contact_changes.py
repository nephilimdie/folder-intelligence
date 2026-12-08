"""Le modifiche alla rubrica, sempre reversibili: prima di cambiare si fa la copia completa del
giorno e si copia (cifrato) ogni contatto coinvolto; la modifica entra in Cronologia con cosa è
cambiato campo per campo, e da lì si annulla rimettendo i contatti com'erano."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from .address_book import AddressBook
from .card_diff import CardDiff
from .contact_backups import PURPOSE, ContactBackups

KIND_PREFIX = "contacts_"


class ContactChanges:
    def __init__(self, book: AddressBook, folder: Path | None = None) -> None:
        self.book = book
        self.backups = ContactBackups(book, folder)

    @property
    def folder(self) -> Path:
        return self.backups.folder

    def apply(self, kind: str, diffs: list[CardDiff], affected: list[str],
              change: Callable[[], list[str]]) -> str:
        """Esegue `change` (restituisce gli id creati) dopo aver copiato i contatti `affected`.
        `diffs` descrive la modifica per la Cronologia. Restituisce l'id dell'operazione."""
        from .. import audit, crypto

        self.backups.ensure_today()
        op_id = audit.new_id()
        crypto.write_encrypted(self.folder / f"{op_id}.enc", self.book.snapshot(affected), PURPOSE)
        created: list[str] = []
        failed: list[dict] = []
        try:
            created = change()
        except Exception as err:   # stopped halfway: what was done stays undoable
            failed = [{"error": str(err)}]
            raise
        finally:
            audit.append({"event": "operation", "id": op_id, "ts": audit.now(), "kind": KIND_PREFIX + kind,
                          "source": "app", "root": "Contatti", "failed": failed,
                          "moves": [d.to_move() for d in diffs],
                          "contacts": {"affected": affected, "created": created}})
        return op_id

    def undo(self, op_id: str) -> int:
        """Rimette i contatti com'erano prima dell'operazione; restituisce quante righe tornano."""
        from .. import audit, crypto

        event = next((e for e in audit.events() if e.get("event") == "operation" and e.get("id") == op_id), None)
        if event is None or not str(event.get("kind", "")).startswith(KIND_PREFIX):
            raise LookupError("not a contacts change")
        created = (event.get("contacts") or {}).get("created", [])
        present = {c.id for c in self.book.cards()}
        self.book.delete([i for i in created if i in present])
        self.book.restore(crypto.read_encrypted(self.folder / f"{op_id}.enc", PURPOSE))
        moves = event.get("moves", [])
        audit.append({"event": "undo", "id": audit.new_id(), "ts": audit.now(), "target": op_id, "failed": [],
                      "restored": [{"from": m.get("dst"), "to": m.get("src")} for m in moves]})
        return len(moves)
