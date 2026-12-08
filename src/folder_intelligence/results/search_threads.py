"""Le ricerche fatte dall'app, ognuna con le domande con cui è stata raffinata: per ritrovarle e
riprenderle anche dopo un riavvio. Cifrate in `threads.enc`, come il resto dei dati dell'app."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

PURPOSE = "threads"
KEPT = 40


class SearchThreadRepository:
    def __init__(self, path: Path | None = None) -> None:
        self._path = path

    @property
    def path(self) -> Path:
        from ..audit import app_home

        return self._path or app_home() / "threads.enc"

    def list(self, limit: int = KEPT) -> list[dict[str, Any]]:
        """Le più recenti prima; la stessa ricerca fatta più volte (stesse domande) compare una volta sola."""
        seen: set[tuple[str, ...]] = set()
        out = []
        for t in sorted(self._load(), key=lambda t: t["updated"], reverse=True):
            asked = tuple(q.strip().lower() for q in t.get("questions") or [t.get("title", "")])
            if asked not in seen:
                seen.add(asked)
                out.append(t)
        return out[:limit]

    def record(self, thread: str, question: str, total: int | None) -> None:
        """Una domanda fatta in una ricerca (la prima le dà il titolo) e quanti file ha trovato."""
        threads = self._load()
        now = datetime.now().isoformat(timespec="seconds")
        found = next((t for t in threads if t["id"] == thread), None)
        if found is None:
            found = {"id": thread, "title": question, "questions": [], "total": None, "started": now}
            threads.append(found)
        if not found["questions"] or found["questions"][-1] != question:
            found["questions"].append(question)
        if total is not None:
            found["total"] = total
        found["updated"] = now
        self._save(sorted(threads, key=lambda t: t["updated"], reverse=True)[:KEPT])

    def forget(self, thread: str) -> None:
        self._save([t for t in self._load() if t["id"] != thread])

    def _load(self) -> list[dict[str, Any]]:
        from .. import crypto

        try:
            return list(json.loads(crypto.read_encrypted(self.path, PURPOSE)).get("threads") or [])
        except Exception:
            return []

    def _save(self, threads: list[dict[str, Any]]) -> None:
        from .. import crypto

        crypto.write_encrypted(self.path, json.dumps({"threads": threads}).encode(), PURPOSE)
