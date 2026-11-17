"""Salva l'ultima ricerca con un nome."""

import re

from .. import results
from ..i18n import N_, _
from ..intents import Intent
from .base import Command, Request
from .results_reply import _no_results


class SaveSearchCommand(Command):
    name = "save_search"
    group = "ricerca"
    needs_folder = False
    description = N_("Salva l'ultima ricerca con un nome, per ritrovarla e aggiornarla")
    examples = (N_("salva questa ricerca come Viaggi"),)
    priority = 15
    explicit_only = True
    params = ("name",)

    def match(self, req: Request):
        m = re.search(r"\b(?:salva|save)\s+(?:questa|la|this|the)\s+(?:ricerca|search)(?:\s+(?:come|as|con nome|named)"
                      r"\s+[\"«']?(.+?)[\"»']?)?\s*$", req.text, re.I)
        return {"name": (m.group(1) or "").strip() or None, "path": None} if m else None

    def preview(self, ctx, intent: Intent) -> str:
        rs = ctx.last_results
        query = rs.query if rs else "?"
        return _("Salvo la ricerca «{query}» come «{name}»", query=query, name=intent.args.get("name") or query)

    async def run(self, ctx, intent: Intent) -> str:
        rs = ctx.last_results
        if rs is None:
            return _no_results()
        entry = results.save_search(rs, results.safe_name(intent.args.get("name") or rs.query))
        return _("💾 Ricerca salvata come «{name}». Per riaprirla: 'apri la ricerca {name}'.", name=entry.name)
