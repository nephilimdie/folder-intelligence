"""Ricerche salvate e recenti: elenca, riapri, elimina, togli l'etichetta."""

import re

from .. import results
from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, CommandResult, Request
from .results_reply import results_reply


class SavedSearchesCommand(Command):
    name = "saved_searches"
    group = "ricerca"
    needs_folder = False
    description = N_("results_saved.saved_recent_searches_list_reopen_delete")
    examples = (N_("results_saved.saved_searches_2"), N_("results_saved.open_search_trips"))
    priority = 15
    explicit_only = True   # elimina ricerche e toglie etichette
    params = ("name", "action")

    def match(self, req: Request):
        the = vocab.alt("saved.the")
        m = re.search(rf"\b(?:{vocab.alt('saved.open')})\s+(?:(?:{the})\s+)?(?:{vocab.alt('saved.search')})\s+"
                      rf"[\"«']?(.+?)[\"»']?\s*$", req.text, re.I)
        if m:
            return {"name": m.group(1).strip(), "action": "open", "path": None}
        m = re.search(rf"\b(?:{vocab.alt('saved.delete')})\s+(?:(?:{the})\s+)?(?:{vocab.alt('saved.saved_search')})"
                      rf"\s+[\"«']?(.+?)[\"»']?\s*$", req.text, re.I)
        if m:
            return {"name": m.group(1).strip(), "action": "delete", "path": None}
        m = re.search(rf"\b(?:{vocab.alt('saved.untag')})\s+(?:l'?\s*|the\s+)?(?:{vocab.alt('saved.tag')})\s+"
                      rf"[\"«']?(.+?)[\"»']?\s*$", req.text, re.I)
        if m:
            return {"name": m.group(1).strip(), "action": "untag", "path": None}
        if req.has(*vocab.words("saved.list")):
            return {"action": "list", "path": None}
        if req.has(*vocab.words("saved.recent")):
            return {"action": "recent", "path": None}
        return None

    def preview(self, ctx, intent: Intent) -> str:
        name = intent.args.get("name") or "?"
        return {"delete": _("results_saved.ll_delete_saved_search", name=name),
                "untag": _("results_saved.ll_remove_tag_files", name=name),
                "open": _("results_saved.ll_reopen_search", name=name)}.get(intent.args.get("action"),
                                                                    _("results_saved.ll_show_saved_searches"))

    async def run(self, ctx, intent: Intent) -> str:
        action = intent.args.get("action", "list")
        name = str(intent.args.get("name") or "")
        if action == "recent":
            hist = results.history()
            if not hist:
                return _("results_saved.no_recent_searches")
            lines = [_("results_saved.recent_searches")] + [f"  • «{h['query']}» — {h['count']} " + _("common.files") for h in hist]
            return CommandResult("\n".join(lines), {"history": hist})
        if action == "list":
            items = results.saved()
            if not items:
                return _("results_saved.no_saved_searches_after_search_save")
            lines = [_("results_saved.saved_searches")]
            for s in items:
                where = {"tag": _("common.finder_tag"), "aliases": _("common.folder_aliases")}.get(s.destination or "", "")
                lines.append(f"  • {s.name} — «{s.query}»" + (f" · {where}, {len(s.paths)} " + _("common.files") if where else ""))
            lines.append(_("results_saved.reopen_one_open_search_name"))
            return CommandResult("\n".join(lines), {"saved": [s.__dict__ for s in items]})
        entry = results.get_saved(name)
        if entry is None:
            return _("common.cant_find_saved_search_type", name=name)
        if action == "delete":
            results.delete_saved(entry.name)
            return _("results_saved.search_deleted_files_were_not_touched", name=entry.name)
        if action == "untag":
            n = await ctx.blocking(results.remove_from_finder, entry.paths, entry.name)
            entry.paths, entry.destination = [], None
            results.update_saved(entry)
            return _("results_saved.tag_removed_files", name=entry.name, n=n)
        rs = await results.run_saved(entry, ctx.intelligence)
        ctx.last_results = rs
        return results_reply(rs, _("results_saved.search_files", name=entry.name, n=len(rs.visible())))
