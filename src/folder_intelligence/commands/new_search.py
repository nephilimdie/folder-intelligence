"""Chiude la ricerca in corso: le frasi successive non la continuano più."""

from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, Request


class NewSearchCommand(Command):
    name = "new_search"
    group = "ricerca"
    needs_folder = False
    description = N_("new_search.closes_current_search_look_something_else")
    examples = (N_("new_search.new_search"),)
    priority = 15
    keywords = vocab.words("new_search.keywords")

    def match(self, req: Request):
        return {} if req.has(*self.keywords) else None

    async def run(self, ctx, intent: Intent) -> str:
        ctx.shared["last_results"] = None
        return _("new_search.ok_search_closed_boxes_stay_right")
