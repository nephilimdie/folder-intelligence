"""Le copie complete della rubrica (repository), cifrate: una al giorno, prima di ogni modifica e
quando apri Contatti, tenute 30 giorni. Ogni copia sa rimettere i contatti nel loro account."""

from __future__ import annotations

import json
import re
from datetime import date, timedelta
from pathlib import Path

from .address_book import AddressBook

PURPOSE = "contacts-backup"
KEEP_DAYS = 30
_NAME = re.compile(r"^full-(\d{4}-\d{2}-\d{2})\.(\d+)\.enc$")


class ContactBackups:
    def __init__(self, book: AddressBook, folder: Path | None = None) -> None:
        self.book = book
        self._folder = folder

    @property
    def folder(self) -> Path:
        from ..audit import app_home

        return self._folder or app_home() / "contacts_backups"

    def ensure_today(self) -> None:
        """La copia di oggi, se non c'è ancora; le copie più vecchie di 30 giorni si tolgono."""
        from .. import crypto

        today = date.today().isoformat()
        if any(b["date"] == today for b in self.list()):
            return
        data = self.book.snapshot_all()
        count = len(json.loads(data))
        crypto.write_encrypted(self.folder / f"full-{today}.{count}.enc", data, PURPOSE)
        self._prune()

    def list(self) -> list[dict]:
        if not self.folder.is_dir():
            return []
        found = [(m, p) for p in self.folder.iterdir() if (m := _NAME.match(p.name))]
        return sorted(({"name": p.name, "date": m.group(1), "contacts": int(m.group(2)), "size": p.stat().st_size}
                       for m, p in found), key=lambda b: b["date"], reverse=True)

    def load(self, name: str) -> list[dict]:
        from .. import crypto

        if not _NAME.match(name):
            raise ValueError("not a contacts backup")
        return json.loads(crypto.read_encrypted(self.folder / name, PURPOSE))

    def _prune(self) -> None:
        oldest = (date.today() - timedelta(days=KEEP_DAYS)).isoformat()
        for b in self.list():
            if b["date"] < oldest:
                (self.folder / b["name"]).unlink(missing_ok=True)
