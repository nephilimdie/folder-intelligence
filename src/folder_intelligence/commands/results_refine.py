"""Filtra o riordina i risultati dell'ultima ricerca con parole."""

import re

from ..i18n import N_, _
from ..intents import Intent
from .base import Command, Request
from .results_reply import _no_results, results_reply


class RefineResultsCommand(Command):
    name = "refine_results"
    group = "ricerca"
    needs_folder = False
    description = N_("Filtra o riordina i risultati dell'ultima ricerca (tipo, data, cartella, ordine)")
    examples = (N_("solo i pdf"), N_("ordina per data"))
    priority = 15
    params = ("text",)
    _START = re.compile(r"^(?:e\s+|and\s+)?(?:solo|soltanto|only|ordina|ordinali|sort|togli quelli|escludi|tranne|"
                        r"senza quelli|exclude|remove those|mostrali tutti|tutti i risultati|togli i filtri|"
                        r"show all|clear filters|(?:del|dal|nel|from|of)\s+(?:19|20)\d\d$|"
                        r"(?:quelli\s+|those\s+)?(?:sopra|sotto|oltre|piu di|meno di|tra|fra|above|over|under|below|"
                        r"more than|less than|between)\s+(?:i\s+|the\s+)?(?:€\s*)?\d)")

    def match(self, req: Request):
        norm = req.norm.strip(" ?!.")
        if "agenda" in norm or "promemoria" in norm or "reminder" in norm:
            return None
        return {"text": req.text, "path": None} if self._START.search(norm) else None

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
            return _("Non ho capito come filtrare. Prova: 'solo i pdf', 'del 2024', 'togli quelli in Downloads', "
                     "'ordina per data', 'mostrali tutti'.")
        desc = rs.filters.describe()
        n = len(rs.visible())
        head = (_("🔎 «{query}»: {n} file ({filters}).", query=rs.query, n=n, filters=desc) if desc
                else _("🔎 «{query}»: tutti i {n} file.", query=rs.query, n=n))
        return results_reply(rs, head)
