"""Riordinare una cartella dall'app: proposta da vedere (prima e dopo), file da escludere, sì per
applicare; e la cronologia di ogni modifica, con Annulla su ciascuna. Niente si muove senza un sì."""

from __future__ import annotations

import uuid
from collections import Counter
from pathlib import Path
from typing import Any, Awaitable, Callable

from .. import audit, organizer
from ..i18n import N_, _

Method = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]
KEPT_PLANS = 5
KIND_LABELS = {"organize": N_("app.history_organize"), "dedupe": N_("app.history_dedupe"),
               "rename": N_("app.history_rename"), "place": N_("app.history_place")}


class OrganizeMethods:
    def __init__(self, server: Any) -> None:
        self.server = server
        self.plans: dict[str, organizer.Plan] = {}
        self.conversations: dict[str, list[dict[str, str]]] = {}   # per cartella: le tue note e le risposte

    def methods(self) -> dict[str, Method]:
        return {"organize_plan": self.plan, "organize_ai": self.ask_ai, "organize_apply": self.apply, "history": self.history,
                "history_moves": self.history_moves, "undo": self.undo}

    @property
    def ctx(self):
        return self.server.assistant

    # ------------------------------------------------------------ proposta
    async def plan(self, params: dict[str, Any]) -> dict[str, Any]:
        from ..organizing import OrganizeMethod, OrganizePlanner, document_date

        root = Path(str(params.get("path", ""))).expanduser().resolve()
        if not root.is_dir():
            raise ValueError("folder not found")
        method = OrganizeMethod(str(params.get("method", "type")))
        scan = await self.ctx.get_scan(root, refresh=True)
        if method == OrganizeMethod.TYPE:
            await self.ctx.ensure_classified(scan)
        files = scan.files if params.get("recursive") else [f for f in scan.files if f.path.parent == root]
        plan = OrganizePlanner(document_date(self.ctx.intelligence.index)).plan(files, root, method)
        return self._proposal(root, method.value, files, plan, everything=scan.files)

    def _proposal(self, root: Path, method: str, files: list, plan: organizer.Plan, everything: list | None = None,
                  **extra: Any) -> dict[str, Any]:
        """`everything`: tutti i file della cartella (anche nelle sottocartelle), per l'albero di com'è adesso."""
        from .proposal_tree import ProposalTree

        plan_id = uuid.uuid4().hex[:8]
        self.plans[plan_id] = plan
        for old in list(self.plans)[:-KEPT_PLANS]:
            self.plans.pop(old)
        return {"plan": plan_id, "root": str(root), "method": method, "files": len(files),
                "moves": len(plan.moves), "skipped": len(plan.skipped),
                "before": self._before(root, [f.path for f in files]), "after": self._after(root, plan),
                "before_tree": ProposalTree.before(root, [f.path for f in (everything or files)]),
                "after_tree": ProposalTree.after(root, plan),
                "staying": len(files) - len(plan.moves), **extra}

    async def ask_ai(self, params: dict[str, Any]) -> dict[str, Any]:
        """Tu spieghi a cosa serve la cartella (o cosa cambiare); l'AI propone. È un lavoro: avanzamento
        con gli eventi, la proposta arriva con la fine del lavoro. Niente si muove."""
        from ..i18n import _

        root = Path(str(params.get("path", ""))).expanduser().resolve()
        note = str(params.get("note", "")).strip()
        if not root.is_dir() or not note:
            raise ValueError("folder and a few words about it are needed")
        if self.ctx.ai is None:
            raise ValueError(_("app.organize_ai_off"))
        if params.get("reset"):
            self.conversations.pop(str(root), None)
        ctx = self.ctx.fork()
        return {"job": self.server.start_job(_("app.organize_ai"), ctx,
                                             lambda: self._ask_ai(ctx, root, note, bool(params.get("recursive"))),
                                             command="organize").id}

    async def _ask_ai(self, ctx: Any, root: Path, note: str, recursive: bool):
        from ..commands.base import CommandResult
        from ..organizing import OrganizeAdvisor

        scan = await ctx.get_scan(root, refresh=True)
        files = scan.files if recursive else [f for f in scan.files if f.path.parent == root]
        talk = self.conversations.setdefault(str(root), [])
        talk.append({"role": "user", "content": note})
        reply, folders, plan = await OrganizeAdvisor(ctx.ai, ctx.intelligence.index).propose(
            files, root, talk, ctx.progress, ctx.cancel)
        talk.append({"role": "assistant",
                     "content": reply + " Folders: " + ", ".join(f["name"] for f in folders)})
        return CommandResult(reply, {"proposal": self._proposal(root, "ai", files, plan, everything=scan.files,
                                                                reply=reply, folders=folders)})

    @staticmethod
    def _before(root: Path, paths: list[Path]) -> list[dict[str, Any]]:
        """Com'è adesso: le cartelle di primo livello (con quanti file) e i file sparsi."""
        folders = Counter(p.relative_to(root).parts[0] for p in paths if len(p.relative_to(root).parts) > 1)
        loose = sum(1 for p in paths if p.parent == root)
        rows = [{"name": name, "files": n, "folder": True} for name, n in sorted(folders.items())]
        return rows + ([{"name": "", "files": loose, "folder": False}] if loose else [])

    @staticmethod
    def _after(root: Path, plan: organizer.Plan) -> list[dict[str, Any]]:
        """Come sarà: ogni cartella di destinazione con i file che riceve (e da dove arrivano)."""
        groups: dict[str, list[dict[str, Any]]] = {}
        for m in plan.moves:
            src, dst = Path(m.src), Path(m.dst)
            origin = src.parent.relative_to(root).as_posix() if src.parent != root else ""
            groups.setdefault(dst.parent.relative_to(root).as_posix(), []).append(
                {"src": m.src, "name": dst.name, "from": "" if origin == "." else origin})
        return [{"folder": folder, "files": files} for folder, files in sorted(groups.items())]

    async def apply(self, params: dict[str, Any]) -> dict[str, Any]:
        from ..threads import run_blocking

        plan = self.plans.pop(str(params.get("plan", "")), None)
        if plan is None:
            raise ValueError("plan expired: show the proposal again")
        excluded = set(params.get("exclude") or [])
        plan.moves = [m for m in plan.moves if m.src not in excluded]
        result = await run_blocking(organizer.apply_plan, plan, "app")
        for m in result.done:
            self.ctx.intelligence.index.move(m.src, m.dst)
        self.ctx.invalidate()
        return {"operation": result.operation_id, "moved": len(result.done),
                "failed": [{"name": Path(m.src).name, "error": err} for m, err in result.failed]}

    # ------------------------------------------------------------ cronologia
    async def history(self, params: dict[str, Any]) -> dict[str, Any]:
        ops = audit.operations()[: int(params.get("limit", 100))]
        return {"operations": [{**op.to_dict(), "label": _(KIND_LABELS.get(op.kind, op.kind))} for op in ops]}

    async def history_moves(self, params: dict[str, Any]) -> dict[str, Any]:
        op = audit.find_operation(str(params.get("id", "")))
        if op is None:
            raise ValueError("operation not found")
        restored = {r.get("from") for u in op.undos for r in u.get("restored", [])}
        return {"moves": [{"src": m.get("src"), "dst": m.get("dst"), "restored": m.get("dst") in restored}
                          for m in op.moves]}

    async def undo(self, params: dict[str, Any]) -> dict[str, Any]:
        """Rimette i file dov'erano (anche un'operazione vecchia, non solo l'ultima)."""
        from ..threads import run_blocking

        result = await run_blocking(organizer.undo_operation, str(params.get("id", "")), "app")
        if result is None:
            raise ValueError("operation not found")
        for r in result.restored:
            self.ctx.intelligence.index.move(r["from"], r["to"])
        self.ctx.invalidate()
        return {"restored": len(result.restored), "warnings": result.warnings[:10],
                "failed": [{"name": Path(f["from"]).name, "error": f["error"]} for f in result.failed]}
