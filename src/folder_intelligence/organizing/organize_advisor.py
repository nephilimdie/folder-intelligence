"""Riordino con l'AI: tu spieghi a cosa serve la cartella, il modello propone le cartelle (con il
perché) e poi assegna i file a blocchi. Il risultato è un piano come gli altri: si guarda, si corregge,
si applica solo con un sì e si annulla dalla cronologia."""

from __future__ import annotations

import threading
from collections import Counter
from pathlib import Path
from typing import Any, Callable

from .. import organizer
from ..i18n import language_name
from ..models import FileInfo

BATCH = 100            # file per richiesta di assegnazione
OVERVIEW_FILES = 120   # file d'esempio mostrati al modello per disegnare la struttura
STRUCTURE_LINES = 150  # sottocartelle esistenti mostrate al modello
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
        """(spiegazione, cartelle con il loro scopo, piano). `conversation`: le tue note e le risposte.
        Si riordinano i file sparsi, una cartella di primo livello alla volta (vedi `LooseFiles`)."""
        from .loose_files import LooseFiles

        groups = LooseFiles.groups(files, root)
        total, done = sum(len(g.indexes) for g in groups), 0
        replies: list[str] = []
        folders: list[dict[str, str]] = []
        chosen: dict[int, str] = {}
        for group in groups:
            if cancel is not None and cancel.is_set():
                break
            if progress:
                progress("organize", done, total)
            reply, designed, picks = await self._group(files, root, group, conversation)
            prefix = group.base.relative_to(root).as_posix() if group.base != root else ""
            if reply and picks:   # dove non si sposta nulla la spiegazione confonderebbe
                replies.append(f"{prefix}: {reply}" if prefix and len(groups) > 1 else reply)
            folders += [{**f, "name": "/".join(x for x in (prefix, f["name"]) if x)} for f in designed]
            chosen.update({i: "/".join(x for x in (prefix, folder) if x) for i, folder in picks.items()})
            done += len(group.indexes)
        if progress:
            progress("organize", total, total)
        return "\n\n".join(replies), folders, self._plan(files, root, {i + 1: f for i, f in chosen.items()})

    async def _group(self, files: list[FileInfo], root: Path, group: Any,
                     conversation: list[dict[str, str]]) -> tuple[str, list[dict[str, str]], dict[int, str]]:
        """Disegno e assegnazione dentro una cartella: (spiegazione, cartelle nuove, {file: cartella relativa})."""
        from ..prompts import instruction

        mine = [files[i] for i in group.indexes]
        lines = [self._line(n, f, group.base) for n, f in enumerate(mine, 1)]
        design = await self.ai.generate_json(
            self._overview(mine, root, group, lines, conversation),
            system=instruction("organize.design", language=language_name()), schema=DESIGN_SCHEMA)
        designed = [{"name": self._clean(f.get("name", "")), "purpose": str(f.get("purpose", ""))}
                    for f in design.get("folders", []) if self._clean(f.get("name", ""))]
        options = list(dict.fromkeys([f["name"] for f in designed] + group.existing))
        picks: dict[int, str] = {}
        for start in range(0, len(mine), BATCH):
            answer = await self.ai.generate_json(
                "\n".join(lines[start:start + BATCH]),
                system=instruction("organize.assign", folders="\n".join(f"- {n}" for n in options),
                                   rule=self._top_rule(group, root)),
                schema=ASSIGN_SCHEMA)
            for row in answer.get("assign", []):
                folder, n = self._clean(str(row.get("folder", ""))), int(row.get("i", 0))
                if folder in options and 1 <= n <= len(mine):
                    picks[group.indexes[n - 1]] = folder
        return str(design.get("reply", "")), designed, picks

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
            parts = f.path.relative_to(root).parts
            if len(parts) > 1 and Path(folder).parts[0] != parts[0]:
                continue   # le cartelle che ci sono (un lavoro, un cliente) non si mescolano: resta nella sua
            dst = organizer.unique_destination(target / f.name, reserved)
            reserved.add(dst)
            plan.moves.append(organizer.Move(str(f.path), str(dst), folder))
        return plan

    def _overview(self, files: list[FileInfo], root: Path, group: Any, lines: list[str],
                  conversation: list[dict[str, str]]) -> str:
        kinds = Counter(f.category for f in files)
        talk = "\n".join(f"{'User' if m['role'] == 'user' else 'You'}: {m['content']}" for m in conversation)
        step = max(1, len(lines) // OVERVIEW_FILES)
        if group.base == root:
            scope = (f"You organize the loose files at the top of the folder \"{root.name}\". Its existing folders "
                     "stay; put a file into one only when it clearly belongs there (its name or content is about it), "
                     "otherwise make a new folder or keep it:")
        else:
            scope = (f"You organize ONLY the loose files directly inside \"{group.base.name}\", one of the user's "
                     f"existing folders in \"{root.name}\" (folder names are relative to \"{group.base.name}\"). "
                     "Its existing subfolders (they stay, and you may put files into them):")
        existing = "\n".join(f"- {name}" for name in group.existing[:STRUCTURE_LINES]) or "(none)"
        return (f"{scope}\n{existing}\n"
                f"Loose files to place: {len(files)} ({', '.join(f'{k} {n}' for k, n in kinds.most_common())})\n"
                f"Conversation so far:\n{talk}\n\nThe loose files:\n" + "\n".join(lines[::step][:OVERVIEW_FILES]))

    @staticmethod
    def _top_rule(group: Any, root: Path) -> str:
        """In cima alla cartella le cartelle esistenti sono i lavori/clienti: un file ci va solo se è loro."""
        if group.base != root or not group.existing:
            return ""
        from ..prompts import instruction

        return instruction("organize.top_rule", existing=", ".join(group.existing[:40]))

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
        return "/".join(p[:60] for p in parts[:4])
