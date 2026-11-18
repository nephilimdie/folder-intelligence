"""Rinomina i file in base al contenuto (anteprima, conferma, annullabile)."""

import re

from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, CommandResult, Request

PREVIEW = 20


def _untouched(skipped) -> list[str]:
    """Cosa NON viene toccato e perché (solo i motivi che contano per chi decide)."""
    from ..renaming import SkipReason

    counts = {r: sum(1 for p in skipped if p.reason is r) for r in (SkipReason.NOT_UNDERSTOOD,
                                                                  SkipReason.NOT_ENOUGH)}
    lines = []
    if counts[SkipReason.NOT_UNDERSTOOD]:
        lines.append(_("rename_files.wont_touch_other_files_generic", n=counts[SkipReason.NOT_UNDERSTOOD]))
    if counts[SkipReason.NOT_ENOUGH]:
        lines.append(_("rename_files.wont_touch_files_know_too",
                       n=counts[SkipReason.NOT_ENOUGH]))
    return ["\n" + "\n".join(lines)] if lines else []


class RenameFilesCommand(Command):
    name = "rename"
    group = "organizzazione"
    description = N_("rename_files.renames_files_based_their_content_date")
    examples = (N_("rename_files.rename_files_odd_names"), N_("rename_files.rename_these_results"))
    priority = 28
    destructive = True
    explicit_only = True
    params = ("scope", "all")
    param_docs = {"scope": "results — when the user means the files of the active search",
                  "all": "true — rename every file, not only the ones with meaningless names"}

    def match(self, req: Request):
        if not re.search(rf"\b(?:{vocab.alt('rename.verbs')})", req.norm):
            return None
        results = bool(re.search(rf"\b(?:{vocab.alt('rename.results')})\b", req.norm))
        return {"scope": "results" if results else None,
                "all": bool(re.search(rf"\b(?:{vocab.alt('rename.all')})\b", req.norm))}

    def preview(self, ctx, intent: Intent) -> str:
        return _("rename_files.ll_rename_files_based_their_content")

    @staticmethod
    def _box(ctx, plan) -> None:
        """I file da rinominare nel box a destra, ognuno con il nome nuovo come titolo."""
        from pathlib import Path

        from .. import results

        rs = results.ResultSet.from_paths(_("rename_files.rename"), [m.src for m in plan.moves], ctx.intelligence.index,
                                          N_("sources.rename"), limit=None)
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
                reasons = ["\n" + _("rename_files.names_already_look_clear_rename_anyway")]
            return _("rename_files.nothing_rename", where=where) + "".join(reasons)
        ctx.pending = plan
        lines = [_("rename_files.ll_rename_only_these_files_they", n=len(plan),
                   where=where)]
        lines += [f"  {Path(m.src).name}\n    → {Path(m.dst).name}" for m in plan.moves[:PREVIEW]]
        if len(plan) > PREVIEW:
            lines.append(_("rename_files.more_full_list_new_names_box",
                           n=len(plan) - PREVIEW))
        lines += _untouched(skipped)
        lines.append("\n" + _("rename_files.confirm_renaming_these_files_yes_no", n=len(plan)))
        self._box(ctx, plan)
        return CommandResult("\n".join(lines), {"plan": {"kind": "rename", "count": len(plan),
                             "moves": [{"src": m.src, "dst": m.dst} for m in plan.moves]}})
