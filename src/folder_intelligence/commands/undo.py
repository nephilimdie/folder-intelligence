from pathlib import Path

from .. import audit, organizer
from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, CommandResult, Request


class UndoCommand(Command):
    name = "undo"
    group = "organizzazione"
    needs_folder = False
    description = N_("undo.restores_last_operation_specific_one_history")
    examples = (N_("common.undo_last_operation"), N_("undo.undo_operation_2"))
    keywords = vocab.words("undo.keywords")
    priority = 23
    params = ("ref",)
    destructive = True

    def match(self, req: Request):
        m = req.search(rf"\b(?:{vocab.alt('undo.verbs')})\s+(?:l'?\s*|the\s+)?"
                       rf"(?:{vocab.alt('undo.operation')})\s*#?\s*([0-9a-f]{{1,12}})\b")
        if m:
            return {"ref": m.group(1), "path": None}
        return {"path": None} if req.has(*self.keywords) else None

    async def run(self, ctx, intent: Intent) -> str:
        ctx.pending = None
        ref = intent.args.get("ref")
        if ref:
            op = audit.find_operation(ref)
            if op is None:
                return _("undo.no_operation_history_type_show_history", ref=ref)
            if not op.undoable:
                return _("undo.operation_has_already_been_undone", id=op.id)
            result = await ctx.blocking(organizer.undo_operation, op.id, ctx.source)
        else:
            result = await ctx.blocking(organizer.undo_last, ctx.source)
        if result is None:
            return _("undo.there_are_no_operations_undo")
        for r in result.restored:
            ctx.intelligence.index.move(r["from"], r["to"])
        ctx.invalidate()
        msg = _("undo.operation_restored_files_their_original_location",
                id=result.operation_id, n=len(result.restored))
        for w in result.warnings[:10]:
            msg += f"\n  ❗ {w}"
        if result.failed:
            msg += "\n" + _("undo.could_not_restored", n=len(result.failed))
            msg += "".join(f"\n  {Path(f['from']).name}: {f['error']}" for f in result.failed[:10])
        await ctx.memory.save("undo", msg)
        return CommandResult(msg, {"operation_id": result.operation_id, "undo_id": result.undo_id,
                                   "restored": result.restored, "failed": result.failed,
                                   "warnings": result.warnings})
