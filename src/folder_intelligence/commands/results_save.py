"""Salva l'ultima ricerca con un nome."""

import re

from .. import results
from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, Request
from .results_reply import _no_results


class SaveSearchCommand(Command):
    name = "save_search"
    group = "ricerca"
    needs_folder = False
    description = N_("results_save.saves_last_search_name_find_again")
    examples = (N_("results_save.save_search_trips"),)
    priority = 15
    explicit_only = True
    params = ("name",)

    def match(self, req: Request):
        m = re.search(rf"\b(?:{vocab.alt('save_search.verbs')})\s+(?:{vocab.alt('save_search.this')})\s+"
                      rf"(?:{vocab.alt('save_search.search')})(?:\s+(?:{vocab.alt('save_search.as')})"
                      rf"\s+[\"«']?(.+?)[\"»']?)?\s*$", req.text, re.I)
        return {"name": (m.group(1) or "").strip() or None, "path": None} if m else None

    def preview(self, ctx, intent: Intent) -> str:
        rs = ctx.last_results
        query = rs.query if rs else "?"
        return _("results_save.ll_save_search", query=query, name=intent.args.get("name") or query)

    async def run(self, ctx, intent: Intent) -> str:
        rs = ctx.last_results
        if rs is None:
            return _no_results()
        entry = results.save_search(rs, results.safe_name(intent.args.get("name") or rs.query))
        return _("results_save.search_saved_reopen_open_search", name=entry.name)
