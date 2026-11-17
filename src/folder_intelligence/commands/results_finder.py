"""Mette i risultati nel Finder (etichetta o cartella di alias)."""

import re

from .. import results
from ..i18n import N_, _
from ..intents import Intent
from .base import Command, CommandResult, Request
from .results_reply import _no_results


class ResultsToFinderCommand(Command):
    name = "results_to_finder"
    group = "ricerca"
    needs_folder = False
    description = N_("Mette i risultati nel Finder: etichetta (o cartella di alias, vedi impostazioni)")
    examples = (N_("metti i risultati nel Finder"), N_("etichetta questi risultati come Bollette"))
    priority = 15
    explicit_only = True
    params = ("name", "mode", "of")
    param_docs = {"of": "duplicates — only when the user asks to tag the duplicate copies"}

    def match(self, req: Request):
        norm = req.norm
        if not req.has("risultat", "result", "questi file", "these files", "etichett", "tag them", "label them"):
            return None
        if not req.has("finder", "etichett", "tag", "label", "cartella", "folder", "metti", "put", "salva i risultati",
                       "save the results"):
            return None
        if req.has("salva questa ricerca", "salva la ricerca", "save this search", "save the search"):
            return None
        if re.match(r"^(togli|rimuovi|elimina|remove|delete)\b", norm):
            return None  # "togli l'etichetta X" è un altro comando
        m = re.search(r"\b(?:come|chiamat[ao]|nome|as|called|named)\s+[\"«']?(.+?)[\"»']?\s*$", req.text, re.I) \
            or re.search(r"\b(?:etichett\w*|tag|label)\s+(?:del\s+finder\s+|finder\s+)?[\"«']?([^\s\"«»']+)[\"»']?\s+"
                         r"(?:a|ai|agli|alle|al|sui|sugli|alle|to|on)\b", req.text, re.I)
        mode = "aliases" if re.search(r"\b(cartella|folder)\b", norm) and "finder" not in norm else None
        of = "duplicates" if re.search(r"\bduplicat|\bdoppi|\bduplicates?\b", norm) else None
        return {"name": m.group(1).strip() if m else None, "mode": mode, "of": of, "path": None}

    def preview(self, ctx, intent: Intent) -> str:
        rs = ctx.last_results
        if rs is None:
            return _("Mettere i risultati nel Finder (ma non c'è ancora una ricerca)")
        name = intent.args.get("name") or rs.query
        if intent.args.get("mode") == "aliases":
            return _("Creo la cartella di alias «{name}» con {n} file della ricerca «{query}»", name=name,
                     n=len(rs.visible()), query=rs.query)
        return _("Metto l'etichetta del Finder «{name}» su {n} file della ricerca «{query}»", name=name,
                 n=len(rs.visible()), query=rs.query)

    async def run(self, ctx, intent: Intent) -> str:
        rs = ctx.last_results
        if rs is None:
            return _no_results()
        if intent.args.get("of") == "duplicates" and rs.query != _("copie duplicate"):
            # hai chiesto i duplicati ma gli ultimi risultati sono altri: non si tocca niente
            return _("Prima cerco i duplicati: scrivi 'trova i duplicati', poi ripeti la richiesta "
                     "(l'etichetta andrà solo sulle copie, non sui file da tenere).")
        paths = [h.path for h in rs.visible()]
        name = intent.args.get("name") or rs.query
        res = await ctx.blocking(results.to_finder, paths, name, intent.args.get("mode"))
        results.save_search(rs, results.safe_name(name), destination=res["mode"], paths=paths)
        if res["mode"] == "aliases":
            msg = _("📂 Creata la cartella «{name}» con {n} collegamenti ai file (gli originali restano dove sono): "
                    "{folder}", name=res["name"], n=res["added"], folder=res["folder"])
        else:
            msg = _("📌 {n} file etichettati «{name}» nel Finder (nessun file spostato). Li trovi nella barra laterale "
                    "del Finder sotto Etichette, o cercando l'etichetta.", n=res["tagged"], name=res["name"])
        msg += "\n" + _("Ricerca salvata come «{name}»: i file nuovi che le corrispondono si aggiungeranno da soli "
                        "(col servizio in background). Per toglierla: 'togli l'etichetta {name}'.", name=res["name"])
        if res["failed"]:
            msg += "\n" + _("❗ {n} file non riusciti, es. {example}", n=len(res["failed"]), example=res["failed"][0])
        return CommandResult(msg, {"finder": res})
