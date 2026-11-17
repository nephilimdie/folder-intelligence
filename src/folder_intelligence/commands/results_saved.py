"""Ricerche salvate e recenti: elenca, riapri, elimina, togli l'etichetta."""

import re

from .. import results
from ..i18n import N_, _
from ..intents import Intent
from .base import Command, CommandResult, Request
from .results_reply import results_reply


class SavedSearchesCommand(Command):
    name = "saved_searches"
    group = "ricerca"
    needs_folder = False
    description = N_("Ricerche salvate e recenti: elenca, riapri o elimina")
    examples = (N_("ricerche salvate"), N_("apri la ricerca Viaggi"))
    priority = 15
    explicit_only = True   # elimina ricerche e toglie etichette
    params = ("name", "action")

    def match(self, req: Request):
        m = re.search(r"\b(?:apri|mostra|riapri|rifai|open|show|run)\s+(?:la\s+|the\s+)?(?:ricerca|search)\s+"
                      r"[\"«']?(.+?)[\"»']?\s*$", req.text, re.I)
        if m:
            return {"name": m.group(1).strip(), "action": "open", "path": None}
        m = re.search(r"\b(?:elimina|cancella|delete|remove)\s+(?:la\s+|the\s+)?(?:ricerca salvata|saved search|ricerca)"
                      r"\s+[\"«']?(.+?)[\"»']?\s*$", req.text, re.I)
        if m:
            return {"name": m.group(1).strip(), "action": "delete", "path": None}
        m = re.search(r"\b(?:togli|rimuovi|remove)\s+(?:l'?\s*)?(?:etichetta|tag|label)\s+[\"«']?(.+?)[\"»']?\s*$",
                      req.text, re.I)
        if m:
            return {"name": m.group(1).strip(), "action": "untag", "path": None}
        if req.has("ricerche salvate", "saved searches"):
            return {"action": "list", "path": None}
        if req.has("ricerche recenti", "cronologia ricerche", "cronologia delle ricerche", "recent searches",
                   "search history"):
            return {"action": "recent", "path": None}
        return None

    def preview(self, ctx, intent: Intent) -> str:
        name = intent.args.get("name") or "?"
        return {"delete": _("Elimino la ricerca salvata «{name}»", name=name),
                "untag": _("Tolgo l'etichetta «{name}» dai file", name=name),
                "open": _("Riapro la ricerca «{name}»", name=name)}.get(intent.args.get("action"),
                                                                    _("Mostro le ricerche salvate"))

    async def run(self, ctx, intent: Intent) -> str:
        action = intent.args.get("action", "list")
        name = str(intent.args.get("name") or "")
        if action == "recent":
            hist = results.history()
            if not hist:
                return _("Nessuna ricerca recente.")
            lines = [_("Ricerche recenti:")] + [f"  • «{h['query']}» — {h['count']} " + _("file") for h in hist]
            return CommandResult("\n".join(lines), {"history": hist})
        if action == "list":
            items = results.saved()
            if not items:
                return _("Nessuna ricerca salvata. Dopo una ricerca: 'salva questa ricerca come …'.")
            lines = [_("Ricerche salvate:")]
            for s in items:
                where = {"tag": _("etichetta del Finder"), "aliases": _("cartella di alias")}.get(s.destination or "", "")
                lines.append(f"  • {s.name} — «{s.query}»" + (f" · {where}, {len(s.paths)} " + _("file") if where else ""))
            lines.append(_("Per riaprirne una: 'apri la ricerca <nome>'."))
            return CommandResult("\n".join(lines), {"saved": [s.__dict__ for s in items]})
        entry = results.get_saved(name)
        if entry is None:
            return _("Non trovo una ricerca salvata «{name}». Scrivi 'ricerche salvate' per l'elenco.", name=name)
        if action == "delete":
            results.delete_saved(entry.name)
            return _("Ricerca «{name}» eliminata (i file non sono stati toccati).", name=entry.name)
        if action == "untag":
            n = await ctx.blocking(results.remove_from_finder, entry.paths, entry.name)
            entry.paths, entry.destination = [], None
            results.update_saved(entry)
            return _("Etichetta «{name}» tolta da {n} file.", name=entry.name, n=n)
        rs = await results.run_saved(entry, ctx.intelligence)
        ctx.last_results = rs
        return results_reply(rs, _("🔎 Ricerca «{name}»: {n} file.", name=entry.name, n=len(rs.visible())))
