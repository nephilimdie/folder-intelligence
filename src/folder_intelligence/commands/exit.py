from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, Request


class ExitCommand(Command):
    name = "exit"
    group = "sistema"
    needs_folder = False
    description = N_("exit.closes_chat")
    examples = (N_("exit.exit"),)
    priority = 10

    def match(self, req: Request):
        return {} if req.norm in vocab.words("common.exit") else None

    async def run(self, ctx, intent: Intent) -> str:
        return _("common.see_soon")
