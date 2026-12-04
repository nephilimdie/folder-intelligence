"""Riordino con l'AI: tu spieghi a cosa serve la cartella, il modello propone le cartelle (con il
perché) e poi assegna i file a blocchi. Il risultato è un piano come gli altri: si guarda, si corregge,
si applica solo con un sì e si annulla dalla cronologia."""

from __future__ import annotations

import threading
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from .. import organizer
from ..i18n import language_name
from ..models import FileInfo

BATCH = 100            # file per richiesta di assegnazione
OVERVIEW_FILES = 120   # file d'esempio mostrati al modello per disegnare la struttura
KEEP = "KEEP"
DESIGN_SCHEMA = {"type": "object", "properties": {
    "reply": {"type": "string"},
    "folders": {"type": "array", "items": {"type": "object", "properties": {
        "name": {"type": "string"}, "purpose": {"type": "string"}}, "required": ["name"]}}},
    "required": ["reply", "folders"]}
ASSIGN_SCHEMA = {"type": "object", "properties": {"assign": {"type": "array", "items": {
    "type": "object", "properties": {"i": {"type": "integer"}, "folder": {"type": "string"}},
    "required": ["i", "folder"]}}}, "required": ["assign"]}


class OrganizeAdvisor:
    def __init__(self, ai: Any, index: Any) -> None:
        self.ai = ai
        self.index = index

    async def propose(self, files: list[FileInfo], root: Path, conversation: list[dict[str, str]],
                      progress: Callable[[str, int, int], None] | None = None,
                      cancel: threading.Event | None = None) -> tuple[str, list[dict[str, str]], organizer.Plan]:
        """(spiegazione, cartelle con il loro scopo, piano). `conversation`: le tue note e le risposte."""
        from ..prompts import instruction

        lines = [self._line(i, f, root) for i, f in enumerate(files, 1)]
        design = await self.ai.generate_json(
            self._overview(files, root, lines, conversation),
            system=instruction("organize.design", language=language_name()), schema=DESIGN_SCHEMA)
        folders = [{"name": self._clean(f.get("name", "")), "purpose": str(f.get("purpose", ""))}
                   for f in design.get("folders", []) if self._clean(f.get("name", ""))]
        names = [f["name"] for f in folders]
        chosen: dict[int, str] = {}
        for start in range(0, len(files), BATCH):
            if cancel is not None and cancel.is_set():
                break
            if progress:
                progress("organize", start, len(files))
            answer = await self.ai.generate_json(
                "\n".join(lines[start:start + BATCH]),
                system=instruction("organize.assign", folders="\n".join(f"- {n}" for n in names)),
                schema=ASSIGN_SCHEMA)
            for row in answer.get("assign", []):
                folder = self._clean(str(row.get("folder", "")))
                if folder in names:
                    chosen[int(row.get("i", 0))] = folder
        if progress:
            progress("organize", len(files), len(files))
        return str(design.get("reply", "")), folders, self._plan(files, root, chosen)

    @staticmethod
    def _plan(files: list[FileInfo], root: Path, chosen: dict[int, str]) -> organizer.Plan:
        plan = organizer.Plan(kind="organize", root=str(root))
        reserved: set[Path] = set()
        for i, f in enumerate(files, 1):
            folder = chosen.get(i)
            if not folder:
                continue
            target = root / folder
            if target in f.path.parents:
                continue   # è già dentro (anche in una sua sottocartella): non si appiattisce
            dst = organizer.unique_destination(target / f.name, reserved)
            reserved.add(dst)
            plan.moves.append(organizer.Move(str(f.path), str(dst), folder))
        return plan

    def _overview(self, files: list[FileInfo], root: Path, lines: list[str],
                  conversation: list[dict[str, str]]) -> str:
        kinds = Counter(f.category for f in files)
        years = sorted({datetime.fromtimestamp(f.modified).year for f in files})
        subfolders = sorted({f.path.relative_to(root).parts[0] for f in files if len(f.path.relative_to(root).parts) > 1})
        talk = "\n".join(f"{'User' if m['role'] == 'user' else 'You'}: {m['content']}" for m in conversation)
        step = max(1, len(lines) // OVERVIEW_FILES)
        return (f"Folder: {root.name} ({len(files)} files)\n"
                f"Existing subfolders: {', '.join(subfolders[:40]) or 'none'}\n"
                f"Types: {', '.join(f'{k} {n}' for k, n in kinds.most_common())}\n"
                f"Years: {years[0] if years else '-'}–{years[-1] if years else '-'}\n"
                f"Conversation so far:\n{talk}\n\nSample of the files:\n" + "\n".join(lines[::step][:OVERVIEW_FILES]))

    def _line(self, i: int, f: FileInfo, root: Path) -> str:
        from .organize_planner import document_date

        doc = self.index.get(f.path) or {}
        about = (doc.get("title") or doc.get("description") or "")[:90].replace("\n", " ")
        when = document_date(self.index)(f).strftime("%Y-%m")   # la data del documento, se nota
        return f"{i}. {f.path.relative_to(root).as_posix()} | {f.category} | {when}" + (f" | {about}" if about else "")

    @staticmethod
    def _clean(name: str) -> str:
        """Un nome di cartella sicuro: relativo, senza .. né barre iniziali, al massimo 3 livelli."""
        parts = [p.strip() for p in str(name).replace("\\", "/").split("/") if p.strip() not in ("", ".", "..")]
        return "/".join(p[:60] for p in parts[:3])
