"""Repository del segnalibro nel registro delle modifiche (cifrato in `watch.enc`)."""

from __future__ import annotations

import json
from pathlib import Path

PURPOSE = "watch"


class JournalRepository:
    def __init__(self, path: Path | None = None) -> None:
        self._path = path

    @property
    def path(self) -> Path:
        from ..audit import app_home

        return self._path or app_home() / "watch.enc"

    def _load(self) -> dict:
        from .. import crypto

        try:
            return json.loads(crypto.read_encrypted(self.path, PURPOSE))
        except Exception:
            return {}

    def last_id(self) -> int | None:
        value = self._load().get("last_id")
        return int(value) if value is not None else None

    def known_roots(self) -> set[str]:
        """Le cartelle seguite all'ultimo giro (una cartella nuova va letta per intero una volta)."""
        return set(self._load().get("roots") or [])

    def save(self, event_id: int, roots: list[Path] | None = None) -> None:
        from .. import crypto

        data = {"last_id": int(event_id), "roots": sorted(str(r) for r in roots or [])}
        crypto.write_encrypted(self.path, json.dumps(data).encode(), PURPOSE)
