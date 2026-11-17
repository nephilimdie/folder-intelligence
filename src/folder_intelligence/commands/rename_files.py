"""Rinomina i file in base al contenuto (anteprima, conferma, annullabile)."""

import re

from ..i18n import N_, _
from ..intents import Intent
from .base import Command, CommandResult, Request

PREVIEW = 20


def _untouched(skipped) -> list[str]:
    """Cosa NON viene toccato e perché (solo i motivi che contano per chi decide)."""
    from ..renaming import SkipReason

    counts = {r: sum(1 for p in skipped if p.reason is r) for r in (SkipReason.NOT_UNDERSTOOD,
                                                                  SkipReason.NOT_ENOUGH)}
    lines = []
    if counts[SkipReason.NOT_UNDERSTOOD]:
        lines.append(_("Non tocco altri {n} file con nomi generici: non li ho ancora letti ('indicizza la cartella' "
                       "e riprova).", n=counts[SkipReason.NOT_UNDERSTOOD]))
    if counts[SkipReason.NOT_ENOUGH]:
        lines.append(_("Non tocco {n} file di cui so troppo poco per un nome migliore (es. foto senza testo).",
                       n=counts[SkipReason.NOT_ENOUGH]))
    return ["\n" + "\n".join(lines)] if lines else []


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

    @staticmethod
    def _box(ctx, plan) -> None:
        """I file da rinominare nel box a destra, ognuno con il nome nuovo come titolo."""
        from pathlib import Path

        from .. import results

        rs = results.ResultSet.from_paths(_("da rinominare"), [m.src for m in plan.moves], ctx.intelligence.index,
                                          "rinomina", limit=None)
        for hit, move in zip(rs.hits, plan.moves):
            hit.title = "→ " + Path(move.dst).name
        ctx.last_results = rs

    async def run(self, ctx, intent: Intent) -> str:
        from ..renaming import RenamePlanner

        if intent.args.get("scope") == "results" and ctx.last_results is not None:
            paths, where = [h.path for h in ctx.last_results.visible()], f"«{ctx.last_results.query}»"
        else:
            scan = await ctx.get_scan(intent.path)
            paths, where = [str(f.path) for f in scan.files if not f.cloud_only], str(scan.root)
        from pathlib import Path

        plan, skipped = RenamePlanner(ctx.intelligence.index).plan([Path(p) for p in paths],
                                                                   only_cryptic=not intent.args.get("all"))
        if not plan.moves:
            reasons = _untouched(skipped)
            if not reasons and not intent.args.get("all"):
                reasons = ["\n" + _("I nomi sembrano già chiari; per rinominare comunque: 'rinomina tutti i file'.")]
            return _("Niente da rinominare in {where}.", where=where) + "".join(reasons)
        ctx.pending = plan
        lines = [_("Rinominerò SOLO questi {n} file in {where} (restano nella loro cartella):", n=len(plan),
                   where=where)]
        lines += [f"  {Path(m.src).name}\n    → {Path(m.dst).name}" for m in plan.moves[:PREVIEW]]
        if len(plan) > PREVIEW:
            lines.append(_("  … e altri {n}: l'elenco completo (con i nomi nuovi) è nel box a destra.",
                           n=len(plan) - PREVIEW))
        lines += _untouched(skipped)
        lines.append("\n" + _("Confermi la rinomina di questi {n} file? (sì/no) — potrai annullare con 'annulla "
                               "l'ultima operazione'.", n=len(plan)))
        self._box(ctx, plan)
        return CommandResult("\n".join(lines), {"plan": {"kind": "rename", "count": len(plan),
                             "moves": [{"src": m.src, "dst": m.dst} for m in plan.moves]}})
