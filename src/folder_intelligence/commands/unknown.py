from ..i18n import N_, _
from ..intents import Intent
from .base import Command


class UnknownCommand(Command):
    name = "unknown"
    group = "sistema"
    description = N_("unknown.unrecognized_request")
    priority = 999
    hidden = True

    def match(self, req):
        return None

    async def run(self, ctx, intent: Intent) -> str:
        if ctx.pending:
            return _("unknown.have_pending_operation_answer_yes_run")
        return _("unknown.didnt_understand_try_find_duplicates")
