"""Mette i risultati nel Finder (etichetta o cartella di alias)."""

import re

from .. import results
from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, CommandResult, Request
from .results_reply import _no_results


class ResultsToFinderCommand(Command):
    name = "results_to_finder"
    group = "ricerca"
    needs_folder = False
    description = N_("results_finder.puts_results_finder_tag_folder_aliases")
    examples = (N_("results_finder.put_results_finder"), N_("results_finder.tag_these_results_bills"))
    priority = 15
    explicit_only = True
    params = ("name", "mode", "of")
    param_docs = {"of": "duplicates — only when the user asks to tag the duplicate copies"}

    def match(self, req: Request):
        norm = req.norm
        if not req.has(*vocab.words("finder.results")):
            return None
        if not req.has(*vocab.words("finder.target")):
            return None
        if req.has(*vocab.words("finder.save_search")):
            return None
        if re.match(rf"^({vocab.alt('finder.remove')})\b", norm):
            return None  # "togli l'etichetta X" è un altro comando
        m = re.search(rf"\b(?:{vocab.alt('finder.named')})\s+[\"«']?(.+?)[\"»']?\s*$", req.text, re.I) \
            or re.search(rf"\b(?:{vocab.alt('finder.tag_nouns')})\s+(?:(?:{vocab.alt('finder.of_finder')})\s+)?"
                         rf"[\"«']?([^\s\"«»']+)[\"»']?\s+(?:{vocab.alt('finder.to')})\b", req.text, re.I)
        mode = "aliases" if re.search(rf"\b({vocab.alt('common.folder')})\b", norm) and "finder" not in norm else None
        of = "duplicates" if re.search(rf"\b(?:{vocab.alt('finder.duplicates')})", norm) else None
        return {"name": m.group(1).strip() if m else None, "mode": mode, "of": of, "path": None}

    def preview(self, ctx, intent: Intent) -> str:
        rs = ctx.last_results
        if rs is None:
            return _("results_finder.put_results_finder_but_there_no")
        name = intent.args.get("name") or rs.query
        if intent.args.get("mode") == "aliases":
            return _("results_finder.ll_create_alias_folder_files_search", name=name,
                     n=len(rs.visible()), query=rs.query)
        return _("results_finder.ll_put_finder_tag_files_search", name=name,
                 n=len(rs.visible()), query=rs.query)

    async def run(self, ctx, intent: Intent) -> str:
        rs = ctx.last_results
        if rs is None:
            return _no_results()
        if intent.args.get("of") == "duplicates" and rs.query != _("common.duplicate_copies"):
            # hai chiesto i duplicati ma gli ultimi risultati sono altri: non si tocca niente
            return _("results_finder.first_let_me_find_duplicates_type")
        paths = [h.path for h in rs.visible()]
        name = intent.args.get("name") or rs.query
        res = await ctx.blocking(results.to_finder, paths, name, intent.args.get("mode"))
        results.save_search(rs, results.safe_name(name), destination=res["mode"], paths=paths)
        if res["mode"] == "aliases":
            msg = _("results_finder.created_folder_links_files_originals_stay", name=res["name"], n=res["added"], folder=res["folder"])
        else:
            msg = _("results_finder.files_tagged_finder_no_file_moved", n=res["tagged"], name=res["name"])
        msg += "\n" + _("results_finder.search_saved_new_matching_files_will", name=res["name"])
        if res["failed"]:
            msg += "\n" + _("results_finder.files_failed", n=len(res["failed"]), example=res["failed"][0])
        return CommandResult(msg, {"finder": res})
