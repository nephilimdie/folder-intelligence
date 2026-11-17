"""Rinomina i file in base al contenuto (anteprima, conferma, annullabile)."""

import re

from ..i18n import N_, _
from ..intents import Intent
from .base import Command, CommandResult, Request

PREVIEW = 20


class RenameFilesCommand(Command):
    name = "rename"
    group = "organizzazione"
    description = N_("Rinomina i file in base al contenuto (data, tipo, emittente): prima i nomi che non dicono "
                     "niente come IMG_1234; con 'tutti' anche gli altri. Anteprima, conferma e annulla")
    examples = (N_("rinomina i file con nomi strani"), N_("rinomina questi risultati"))
    priority = 28
    destructive = True
    explicit_only = True
    params = ("scope", "all")
    param_docs = {"scope": "results — when the user means the files of the active search",
                  "all": "true — rename every file, not only the ones with meaningless names"}

    def match(self, req: Request):
        if not re.search(r"\b(?:rinomin\w*|rename|cambi\w* (?:il |i )?nom[ei]|dai (?:un |dei )?nom[ei]|"
                         r"metti (?:dei )?nomi|nomi (?:sensati|migliori|chiari))", req.norm):
            return None
        results = bool(re.search(r"\b(?:quest[ie]|risultat\w*|rinominal[ie]|results?|them)\b", req.norm))
        return {"scope": "results" if results else None,
                "all": bool(re.search(r"\b(?:tutti|tutte|ogni|all|every)\b", req.norm))}

    def preview(self, ctx, intent: Intent) -> str:
        return _("Rinomino i file in base al contenuto (ti mostro prima i nomi nuovi)")

    async def run(self, ctx, intent: Intent) -> str:
        from ..renaming import RenamePlanner, SkipReason

        if intent.args.get("scope") == "results" and ctx.last_results is not None:
            paths, where = [h.path for h in ctx.last_results.visible()], f"«{ctx.last_results.query}»"
        else:
            scan = await ctx.get_scan(intent.path)
            paths, where = [str(f.path) for f in scan.files if not f.cloud_only], str(scan.root)
        from pathlib import Path

        plan, skipped = RenamePlanner(ctx.intelligence.index).plan([Path(p) for p in paths],
                                                                   only_cryptic=not intent.args.get("all"))
        if not plan.moves:
            unread = sum(1 for s in skipped if s.reason is SkipReason.NOT_UNDERSTOOD)
            msg = _("Niente da rinominare in {where}.", where=where)
            if unread:
                msg += " " + _("{n} file non sono ancora stati letti: scrivi 'indicizza la cartella' e riprova.",
                               n=unread)
            elif not intent.args.get("all"):
                msg += " " + _("I nomi sembrano già chiari; per rinominare comunque: 'rinomina tutti i file'.")
            return msg
        ctx.pending = plan
        lines = [_("Rinominerei {n} file in {where} (restano nella loro cartella):", n=len(plan), where=where)]
        lines += [f"  {Path(m.src).name}\n    → {Path(m.dst).name}" for m in plan.moves[:PREVIEW]]
        if len(plan) > PREVIEW:
            lines.append(_("  … e altri {n} file", n=len(plan) - PREVIEW))
        unread = sum(1 for s in skipped if s.reason is SkipReason.NOT_UNDERSTOOD)
        if unread:
            lines.append(_("({n} file saltati: contenuto non ancora letto.)", n=unread))
        lines.append("\n" + _("Confermi? (sì/no) — potrai sempre annullare con 'annulla l'ultima operazione'."))
        return CommandResult("\n".join(lines), {"plan": {"kind": "rename", "count": len(plan),
                             "moves": [{"src": m.src, "dst": m.dst} for m in plan.moves]}})
