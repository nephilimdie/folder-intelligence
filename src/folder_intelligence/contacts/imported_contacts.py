"""I contatti importati da file (repository): per ogni file importato, i suoi contatti. Reimportare
lo stesso file li sostituisce (una rubrica esportata di nuovo, aggiornata). Cifrati in `contacts.enc`."""

from __future__ import annotations

import json
from pathlib import Path

from .contact import Contact
from .vcard_reader import read_vcards

PURPOSE = "contacts"


class ImportedContacts:
    def __init__(self, path: Path | None = None) -> None:
        self._path = path

    @property
    def path(self) -> Path:
        from ..audit import app_home

        return self._path or app_home() / "contacts.enc"

    def contacts(self) -> list[Contact]:
        return [Contact(name=c["name"], id=c["id"], source=label)
                for label, items in self._load().items() for c in items]

    def sources(self) -> dict[str, int]:
        """{"contacts.vcf": 312}: da dove vengono e quanti sono."""
        return {label: len(items) for label, items in self._load().items()}

    def import_file(self, file: Path) -> int:
        """Legge il file .vcf e ne tiene i contatti; restituisce quanti ne ha trovati."""
        found = read_vcards(file.read_text(encoding="utf-8", errors="replace"), file.name)
        if found:
            data = self._load()
            data[file.name] = [{"name": c.name, "id": c.id} for c in found]
            self._save(data)
        return len(found)

    def forget(self, label: str) -> None:
        data = self._load()
        if data.pop(label, None) is not None:
            self._save(data)

    def _load(self) -> dict[str, list[dict[str, str]]]:
        from .. import crypto

        try:
            return dict(json.loads(crypto.read_encrypted(self.path, PURPOSE)).get("sources") or {})
        except Exception:
            return {}

    def _save(self, data: dict[str, list[dict[str, str]]]) -> None:
        from .. import crypto

        crypto.write_encrypted(self.path, json.dumps({"sources": data}).encode(), PURPOSE)
