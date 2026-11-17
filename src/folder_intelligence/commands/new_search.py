"""Chiude la ricerca in corso: le frasi successive non la continuano più."""

from ..i18n import N_, _
from ..intents import Intent
from .base import Command, Request


class NewSearchCommand(Command):
    name = "new_search"
    group = "ricerca"
    needs_folder = False
    description = N_("Chiude la ricerca in corso per cercare altro (i box restano)")
    examples = (N_("nuova ricerca"),)
    priority = 15
    keywords = ("nuova ricerca", "cambiamo argomento", "cambio argomento", "ricominciamo", "new search",
                "start over")

    def match(self, req: Request):
        return {} if req.has(*self.keywords) else None

    async def run(self, ctx, intent: Intent) -> str:
        ctx.shared["last_results"] = None
        return _("Ok, ricerca chiusa (i box restano a destra). Cosa cerchiamo?")
