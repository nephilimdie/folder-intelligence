"""Filtra o riordina i risultati dell'ultima ricerca con parole."""

import re

from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, Request
from .results_reply import _no_results, results_reply


class RefineResultsCommand(Command):
    name = "refine_results"
    group = "ricerca"
    needs_folder = False
    description = N_("results_refine.filtersre_sorts_results_last_search")
    examples = (N_("common.only_pdfs"), N_("common.sort_date"))
    priority = 15
    params = ("text",)
    _START = re.compile(rf"^(?:(?:{vocab.alt('refine.and')})\s+)?(?:{vocab.alt('refine.start')})")

    def match(self, req: Request):
        from ..search_followup import AMOUNT_ORDERS, modifiers

        norm = req.norm.strip(" ?!.")
        if req.has(*vocab.words("refine.not_mine")):
            return None
        if self._START.search(norm) or set(modifiers(norm)) & AMOUNT_ORDERS:   # "qual è la più cara?"
            return {"text": req.text, "path": None}
        return None

    async def run(self, ctx, intent: Intent) -> str:
        rs = ctx.last_results
        if rs is None:
            return _no_results()
        from ..search_followup import modifiers

        if modifiers(str(intent.args.get("text", "")).lower()):
            from .results_reply import follow_up_reply

            return follow_up_reply(rs, str(intent.args.get("text", "")))
        text = str(intent.args.get("text", ""))
        changed = rs.refine(text)
        if not changed and text.strip():
            # nessun filtro nella frase ("dov'è il codice fiscale?"): è un argomento nuovo, quindi una ricerca
            return await ctx.run_intent(Intent("search", args={"query": text.strip(" ?!.")}))
        if not changed:
            return _("results_refine.didnt_understand_how_filter_try")
        desc = rs.filters.describe()
        n = len(rs.visible())
        head = (_("results_refine.files", query=rs.query, n=n, filters=desc) if desc
                else _("results_refine.all_files", query=rs.query, n=n))
        reply = results_reply(rs, head)
        from .results_reply import app_answer

        reply.data["reply"] = app_answer(rs, [])   # "5 file restano: 2019 · solo pdf."
        return reply
