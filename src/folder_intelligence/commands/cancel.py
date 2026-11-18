from ..i18n import N_, _
from ..intents import NO, Intent
from .base import Command, Request


class CancelCommand(Command):
    name = "cancel"
    group = "sistema"
    description = N_("cancel.cancels_operation_waiting_confirmation")
    priority = 13
    hidden = True

    def match(self, req: Request):
        return {} if req.norm.rstrip("!. ") in NO else None

    async def run(self, ctx, intent: Intent) -> str:
        if ctx.pending:
            what = getattr(ctx.pending, "kind", "")
            ctx.pending = None
            if what == "index":
                return _("cancel.ok_wont_read_files_whenever")
            return _("cancel.ok_operation_cancelled_didnt_touch")
        return _("cancel.no_pending_operation_restore_last_one")
