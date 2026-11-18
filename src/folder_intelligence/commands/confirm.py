from pathlib import Path

from .. import organizer
from ..i18n import N_, _, _n
from ..intents import YES, Intent
from .base import Command, CommandResult, Request


class ConfirmCommand(Command):
    name = "confirm"
    group = "sistema"
    description = N_("confirm.confirms_pending_operation")
    priority = 12
    hidden = True
    destructive = True

    def match(self, req: Request):
        return {} if req.norm.rstrip("!. ") in YES else None

    async def run(self, ctx, intent: Intent) -> str:
        if not ctx.pending:
            return _("confirm.there_no_operation_waiting_confirmation")
        plan, ctx.pending = ctx.pending, None
        from ..assistant import PendingAction

        if isinstance(plan, PendingAction):
            return await plan.run()
        ctx.status(_("confirm.performing_moves", n=len(plan)))
        result = await ctx.blocking(organizer.apply_plan, plan, ctx.source)
        for m in result.done:
            ctx.intelligence.index.move(m.src, m.dst)
        ctx.invalidate()
        n = len(result.done)
        summary = (_n("confirm.file_moved_trash", n) if plan.kind == "dedupe"
                   else _n("confirm.file_renamed", n) if plan.kind == "rename"
                   else _n("confirm.file_organized", n))
        lines = [f"✅ {summary}."]
        if result.failed:
            lines.append(_("confirm.failed", n=len(result.failed)))
            lines += [f"  {Path(m.src).name}: {err}" for m, err in result.failed[:10]]
        await ctx.memory.save(plan.kind, _("confirm.text", kind=plan.kind, root=plan.root,
                                           summary=summary),
                              {"operation_id": result.operation_id})
        if result.operation_id:
            lines.append(_("confirm.recorded_audit_operation_restore_undo_last",
                           id=result.operation_id))
        return CommandResult("\n".join(lines), {
            "operation_id": result.operation_id, "moved": [{"src": m.src, "dst": m.dst} for m in result.done],
            "failed": [{"src": m.src, "error": err} for m, err in result.failed]})
