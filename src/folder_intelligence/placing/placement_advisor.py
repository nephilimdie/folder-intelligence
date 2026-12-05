"""Propone dove mettere un file: le cartelle con file simili (vedi `NeighborFolders`) più la cartella
standard del Mac per quel tipo; se l'AI è accesa sceglie tra queste (o una sottocartella nuova) e
spiega il perché. Niente si sposta qui: è solo la proposta."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..i18n import _, language_name
from .neighbor_folders import NeighborFolders
from .placement import Placement

MAX_CHOICES = 4
MAX_NEW_LEVELS = 2
EXCERPT = 700
STANDARD = {"immagini": "Pictures", "screenshot": "Pictures", "video": "Movies", "audio": "Music"}
NO_STANDARD = {"installer"}   # un installer non ha un "posto": si usa e si butta
SCHEMA = {"type": "object", "properties": {"choices": {"type": "array", "items": {"type": "object", "properties": {
    "folder": {"type": "string"}, "reason": {"type": "string"}}, "required": ["folder"]}}}, "required": ["choices"]}


class PlacementAdvisor:
    def __init__(self, ai: Any, index: Any, home: Path | None = None) -> None:
        self.ai = ai
        self.index = index
        self.home = home or Path.home()

    async def suggest(self, doc: dict[str, Any], companions: list[dict[str, Any]] | None = None) -> list[Placement]:
        """`companions`: gli altri lati dello stesso documento (fronte/retro): si decide guardando tutti."""
        self._companions = companions or []
        choices = await self._choices(doc)
        for c in choices:
            c.same_name = (Path(c.folder) / Path(doc["path"]).name).exists()
        return choices

    async def _choices(self, doc: dict[str, Any]) -> list[Placement]:
        here = Path(doc["path"]).parent
        known = [self._at(f, _("app.place_similar", n=n, names=", ".join(names[:3])), similar=n, samples=names)
                 for f, _score, n, names in NeighborFolders(self.index, self.home).find(
                     self._together(doc), related=[c["path"] for c in self._companions])]
        standard = self._standard(doc.get("category") or "")
        if standard is not None and all(p.folder != str(standard) for p in known):
            known.append(self._at(standard, _("app.place_standard")))
        known = [p for p in known if Path(p.folder) != here]
        if self.ai is None or not known:
            return known[:MAX_CHOICES]
        try:
            chosen = await self._ask(doc, known)
        except Exception:
            chosen = []
        rest = [p for p in known if p.folder not in {c.folder for c in chosen}]
        return [c for c in chosen if Path(c.folder) != here][:MAX_CHOICES - 1] + rest[:max(1, MAX_CHOICES - len(chosen))]

    async def _ask(self, doc: dict[str, Any], known: list[Placement]) -> list[Placement]:
        from ..prompts import instruction

        lines = [f"- {p.display}" + (f" (already holds: {', '.join(p.samples)})" if p.samples else " (standard folder)")
                 for p in known]
        text = (doc.get("text") or "")[:EXCERPT].replace("\n", " ")
        together = "".join(f"Goes with: {c.get('name')} ({c.get('title') or ''}: {(c.get('description') or '')[:160]}); "
                           "put them in the same folder\n" for c in self._companions)
        doc = self._together(doc)
        prompt = (together + f"File: {doc.get('name')}\nType: {doc.get('category') or ''} {doc.get('kind') or ''}\n"
                  f"Title: {doc.get('title') or ''}\nDescription: {doc.get('description') or ''}\n"
                  f"Date: {(doc.get('metadata') or {}).get('date') or ''}\nText: {text}\n\nCandidate folders:\n"
                  + "\n".join(lines))
        answer = await self.ai.generate_json(prompt, system=instruction("place.choose", language=language_name()),
                                             schema=SCHEMA)
        by_display = {p.display: p for p in known}
        out: list[Placement] = []
        for row in answer.get("choices", [])[:MAX_CHOICES]:
            folder = str(row.get("folder", "")).strip().rstrip("/")
            reason = str(row.get("reason", "")).strip()
            if folder in by_display:
                base = by_display[folder]
                out.append(self._at(Path(base.folder), reason or base.reason, similar=base.similar,
                                    samples=base.samples))
            elif (new := self._new_folder(folder, known)) is not None:
                out.append(self._at(new, reason, new=not new.is_dir()))
        seen: set[str] = set()
        return [p for p in out if not (p.folder in seen or seen.add(p.folder))]

    def _together(self, doc: dict[str, Any]) -> dict[str, Any]:
        """Il documento con titolo e descrizione dei suoi altri lati: il retro di una carta d'identità
        da solo dice poco (un codice a barre), con il fronte dice cos'è."""
        if not self._companions:
            return doc
        merged = dict(doc)
        for key in ("title", "description"):
            parts = [str(d.get(key) or "") for d in (doc, *self._companions)]
            merged[key] = " ".join(p for p in parts if p)[:400]
        return merged

    def _at(self, folder: Path, reason: str, **extra: Any) -> Placement:
        return Placement(str(folder), reason, display=Placement.shown(folder, self.home), **extra)

    def _new_folder(self, text: str, known: list[Placement]) -> Path | None:
        """Una sottocartella proposta dall'AI: sotto una candidata o una cartella standard, senza "..",
        al massimo due livelli nuovi."""
        if not text.startswith("~/") or ".." in text.split("/"):
            return None
        path = self.home / text[2:]
        bases = [Path(p.folder) for p in known] + [self.home / name for name in ("Documents", *STANDARD.values())]
        for base in bases:
            if base in path.parents and len(path.relative_to(base).parts) <= MAX_NEW_LEVELS:
                return path
        return None

    def _standard(self, category: str) -> Path | None:
        if category in NO_STANDARD:
            return None
        folder = self.home / STANDARD.get(category, "Documents")
        return folder if folder.is_dir() else None
