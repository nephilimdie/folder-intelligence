"""I gruppi segnati "non sono la stessa persona" (repository): non vengono più proposti. Cifrati."""

from __future__ import annotations

import json
from pathlib import Path

PURPOSE = "contacts-ignored"


class IgnoredDuplicates:
    def __init__(self, path: Path | None = None) -> None:
        self._path = path

    @property
    def path(self) -> Path:
        from ..audit import app_home

        return self._path or app_home() / "contacts_ignored.enc"

    def keys(self) -> set[str]:
        from .. import crypto

        try:
            return set(json.loads(crypto.read_encrypted(self.path, PURPOSE)))
        except Exception:
            return set()

    def add(self, key: str) -> None:
        from .. import crypto

        crypto.write_encrypted(self.path, json.dumps(sorted(self.keys() | {key})).encode(), PURPOSE)
