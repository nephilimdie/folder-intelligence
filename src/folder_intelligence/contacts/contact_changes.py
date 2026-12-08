"""Le modifiche alla rubrica, sempre reversibili: prima di cambiare si copia (cifrata) ogni contatto
coinvolto, la prima volta di ogni giorno anche l'intera rubrica; la modifica entra in Cronologia,
da dove si annulla rimettendo i contatti com'erano."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Callable

from .address_book import AddressBook

PURPOSE = "contacts-backup"
KIND_PREFIX = "contacts_"


class ContactChanges:
    def __init__(self, book: AddressBook, folder: Path | None = None) -> None:
        self.book = book
        self._folder = folder

    @property
    def folder(self) -> Path:
        from ..audit import app_home

        return self._folder or app_home() / "contacts_backups"

    def apply(self, kind: str, lines: list[tuple[str, str]], affected: list[str],
              change: Callable[[], list[str]]) -> str:
        """Esegue `change` (restituisce gli id creati) dopo aver copiato i contatti `affected`.
        `lines` descrive la modifica per la Cronologia: [(prima, dopo)]. Restituisce l'id dell'operazione."""
        from .. import audit, crypto

        self._full_backup()
        op_id = audit.new_id()
        self.folder.mkdir(parents=True, exist_ok=True)
        crypto.write_encrypted(self.folder / f"{op_id}.enc", self.book.snapshot(affected), PURPOSE)
        created: list[str] = []
        failed: list[str] = []
        try:
            created = change()
        except Exception as err:   # stopped halfway: what was done stays undoable
            failed = [{"error": str(err)}]
            raise
        finally:
            audit.append({"event": "operation", "id": op_id, "ts": audit.now(), "kind": KIND_PREFIX + kind,
                          "source": "app", "root": "Contatti", "failed": failed,
                          "moves": [{"src": before, "dst": after} for before, after in lines],
                          "contacts": {"affected": affected, "created": created}})
        return op_id

    def undo(self, op_id: str) -> int:
        """Rimette i contatti com'erano prima dell'operazione; restituisce quanti sono tornati."""
        from .. import audit, crypto

        event = next((e for e in audit.events() if e.get("event") == "operation" and e.get("id") == op_id), None)
        if event is None or not str(event.get("kind", "")).startswith(KIND_PREFIX):
            raise LookupError("not a contacts change")
        created = (event.get("contacts") or {}).get("created", [])
        present = {c.id for c in self.book.cards()}
        self.book.delete([i for i in created if i in present])
        restored = self.book.restore(crypto.read_encrypted(self.folder / f"{op_id}.enc", PURPOSE))
        audit.append({"event": "undo", "id": audit.new_id(), "ts": audit.now(), "target": op_id, "failed": [],
                      "restored": [{"from": m.get("dst"), "to": m.get("src")} for m in event.get("moves", [])]})
        return restored + len(created)

    def _full_backup(self) -> None:
        from .. import crypto

        path = self.folder / f"rubrica-{date.today().isoformat()}.enc"
        if not path.exists():
            self.folder.mkdir(parents=True, exist_ok=True)
            crypto.write_encrypted(path, self.book.export_vcard(), PURPOSE)
