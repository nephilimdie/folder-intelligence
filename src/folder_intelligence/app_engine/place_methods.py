"""Smistare un file appena arrivato: l'app chiede dove metterlo (un lavoro, con la proposta alla fine)
e lo sposta solo quando scegli tu la cartella. Ogni spostamento va in cronologia e si annulla."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Awaitable, Callable

from .. import organizer
from ..i18n import _

Method = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]


class PlaceMethods:
    def __init__(self, server: Any) -> None:
        self.server = server

    def methods(self) -> dict[str, Method]:
        return {"place_suggest": self.suggest, "place_apply": self.apply}

    @property
    def ctx(self):
        return self.server.assistant

    async def suggest(self, params: dict[str, Any]) -> dict[str, Any]:
        path = Path(str(params.get("path", ""))).expanduser()
        if not path.is_file():
            raise ValueError("file not found")
        ctx = self.ctx.fork()
        return {"job": self.server.start_job(_("app.place_job", name=path.name), ctx,
                                             lambda: self._suggest(ctx, path), command="place").id}

    @staticmethod
    async def _suggest(ctx: Any, path: Path):
        from ..commands.base import CommandResult
        from ..placing import PlacementAdvisor

        index = ctx.intelligence.index
        # l'AI legge il documento (modello visivo per le foto): sa cos'è, di chi è, chi l'ha emesso
        deep = ctx.ai is not None
        if ctx.progress:
            ctx.progress("read", 0, 1)
        doc = await PlaceMethods._read(ctx, path, deep)
        companions = await PlaceMethods._companions(ctx, path, doc, deep)
        choices = await PlacementAdvisor(ctx.ai, index).suggest(doc or {"path": str(path), "name": path.name},
                                                               companions)
        text = (_("app.place_found", name=path.name, folder=choices[0].display) if choices
                else _("app.place_nothing", name=path.name))
        return CommandResult(text, {"placement": {"path": str(path), "name": path.name,
                                                  "choices": [c.to_dict() for c in choices],
                                                  "companions": [c["path"] for c in companions]}})

    @staticmethod
    async def _read(ctx: Any, path: Path, deep: bool) -> dict[str, Any] | None:
        """Il file letto: con `deep` anche capito dall'AI (se finora era solo il passo veloce, lo rilegge)."""
        try:
            doc = await ctx.intelligence.analyze(path, deep=deep)
            if deep and doc and not (doc.get("metadata") or {}).get("enriched", True):
                doc = await ctx.intelligence.analyze(path, force=True, deep=True)
            return doc
        except Exception:   # solo su iCloud, illeggibile: si propone col solo nome
            return None

    @staticmethod
    async def _companions(ctx: Any, path: Path, doc: dict[str, Any] | None, deep: bool) -> list[dict[str, Any]]:
        """Gli altri lati dello stesso documento (fronte e retro, pagina 1 e 2): file arrivati insieme che
        l'AI riconosce dello stesso tipo e con lo stesso numero o titolare; il nome uguale aiuta."""
        from ..placing import CompanionFiles
        from ..placing.document_match import DocumentMatch

        from ..classifier import RuleClassifier

        rules = RuleClassifier()
        kind = rules.classify(path)["category"]
        by_name = set(CompanionFiles.of(path))
        nearby = [p for p in CompanionFiles.nearby(path) if p not in by_name and rules.classify(p)["category"] == kind]
        found: list[dict[str, Any]] = []
        for other in [*by_name, *nearby]:
            other_doc = await PlaceMethods._read(ctx, other, deep)
            if other_doc and (other in by_name or (doc and DocumentMatch.same(doc, other_doc))):
                found.append(other_doc)
        return found[:3]

    async def apply(self, params: dict[str, Any]) -> dict[str, Any]:
        """Sposta il file nella cartella scelta (creandola se è nuova); il nome resta, mai sovrascritto."""
        from ..threads import run_blocking

        src = Path(str(params.get("path", ""))).expanduser()
        folder = Path(str(params.get("folder", ""))).expanduser()
        if not src.is_file():
            raise ValueError("file not found")
        if not folder.is_absolute() or ".." in folder.parts or folder.is_file():
            raise ValueError("folder not valid")
        if folder == src.parent:
            raise ValueError("the file is already there")
        plan = organizer.Plan(kind="place", root=str(src.parent),
                              moves=[organizer.Move(str(src), str(folder / src.name), folder.name)])
        result = await run_blocking(organizer.apply_plan, plan, "app")
        if result.failed:
            raise ValueError(result.failed[0][1])
        moved = result.done[0]
        self.ctx.intelligence.index.move(moved.src, moved.dst)
        self.ctx.invalidate()
        return {"operation": result.operation_id, "path": moved.dst}
