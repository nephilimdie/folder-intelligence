from ..i18n import N_
from ..intents import Intent
from .. import vocab
from .base import Command, Request


class HelpCommand(Command):
    name = "help"
    group = "sistema"
    needs_folder = False
    description = N_("help.shows_available_commands")
    examples = (N_("common.help"),)
    priority = 11

    def match(self, req: Request):
        norm = req.norm.rstrip("?! ")
        if norm in vocab.words("help.full"):
            return {"full": True}
        return {} if norm in ("", "?", *vocab.words("help.short")) else None

    async def run(self, ctx, intent: Intent) -> str:
        if intent.args.get("full"):
            return ctx.registry.help_text()
        return ctx.registry.quick_help()
