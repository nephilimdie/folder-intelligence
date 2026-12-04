"""Lo storico delle conversazioni sul riordino: per ogni cartella, cosa hai scritto, cosa ha risposto
l'AI e ogni proposta (con gli spostamenti), per riprendere il discorso o riaprire una proposta vecchia.
Cifrato in `organize.enc`, come il resto dei dati dell'app."""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from .. import organizer

PURPOSE = "organize"
KEPT_TALKS = 100
KEPT_PROPOSALS = 20   # per conversazione


class TalkRepository:
    def __init__(self, path: Path | None = None) -> None:
        self._path = path

    @property
    def path(self) -> Path:
        from ..audit import app_home

        return self._path or app_home() / "organize.enc"

    # ------------------------------------------------------------ lettura
    def talks(self) -> list[dict[str, Any]]:
        """Le conversazioni, dalla più recente: cartella, date, quanti messaggi e proposte."""
        return [{"id": t["id"], "root": t["root"], "started": t["started"], "updated": t["updated"],
                 "first": next((m["content"] for m in t["messages"] if m["role"] == "user"), ""),
                 "messages": len(t["messages"]), "proposals": len(t["proposals"])}
                for t in sorted(self._load(), key=lambda t: t["updated"], reverse=True)]

    def get(self, talk_id: str) -> dict[str, Any] | None:
        return next((t for t in self._load() if t["id"] == talk_id), None)

    def current(self, root: Path) -> dict[str, Any] | None:
        """L'ultima conversazione su quella cartella (si riprende da lì)."""
        mine = [t for t in self._load() if t["root"] == str(root)]
        return max(mine, key=lambda t: t["updated"]) if mine else None

    def proposal(self, proposal_id: str) -> tuple[dict[str, Any], dict[str, Any]] | None:
        for talk in self._load():
            for prop in talk["proposals"]:
                if prop["id"] == proposal_id:
                    return talk, prop
        return None

    # ------------------------------------------------------------ scrittura
    def start(self, root: Path) -> str:
        talks = self._load()
        now = self._now()
        talk = {"id": uuid.uuid4().hex[:10], "root": str(root), "started": now, "updated": now,
                "messages": [], "proposals": []}
        self._save([talk, *sorted(talks, key=lambda t: t["updated"], reverse=True)][:KEPT_TALKS])
        return talk["id"]

    def add_turn(self, talk_id: str, note: str, reply: str, folders: list[dict[str, str]],
                 plan: organizer.Plan) -> str:
        """La tua richiesta, la risposta e la proposta che ne è uscita. Restituisce l'id della proposta."""
        talks = self._load()
        talk = next(t for t in talks if t["id"] == talk_id)
        now = self._now()
        prop_id = uuid.uuid4().hex[:10]
        talk["messages"] += [{"role": "user", "content": note, "at": now},
                             {"role": "assistant", "content": reply, "at": now, "proposal": prop_id}]
        talk["proposals"] = [*talk["proposals"], {
            "id": prop_id, "at": now, "note": note, "reply": reply, "folders": folders, "applied": None,
            "moves": [{"src": m.src, "dst": m.dst, "reason": m.reason} for m in plan.moves]}][-KEPT_PROPOSALS:]
        talk["updated"] = now
        self._save(talks)
        return prop_id

    def mark_applied(self, proposal_id: str, operation_id: str | None) -> None:
        talks = self._load()
        for talk in talks:
            for prop in talk["proposals"]:
                if prop["id"] == proposal_id:
                    prop["applied"] = operation_id
                    self._save(talks)
                    return

    def delete(self, talk_id: str) -> None:
        self._save([t for t in self._load() if t["id"] != talk_id])

    # ------------------------------------------------------------ file cifrato
    def _load(self) -> list[dict[str, Any]]:
        from .. import crypto

        try:
            return list(json.loads(crypto.read_encrypted(self.path, PURPOSE)).get("talks") or [])
        except Exception:
            return []

    def _save(self, talks: list[dict[str, Any]]) -> None:
        from .. import crypto

        crypto.write_encrypted(self.path, json.dumps({"talks": talks}).encode(), PURPOSE)

    @staticmethod
    def _now() -> str:
        return datetime.now().isoformat(timespec="seconds")
