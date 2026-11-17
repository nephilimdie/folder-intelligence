"""Mostra un gruppo di volti: ritagli in Quick Look e le sue foto nel box dei risultati."""

import re

from .. import results
from ..i18n import N_, _
from ..intents import Intent
from .base import Command, CommandResult, Request
from .results_reply import results_reply


class PeopleShowCommand(Command):
    name = "people_show"
    group = "ricerca"
    needs_folder = False
    description = N_("Mostra i volti e le foto di un gruppo riconosciuto")
    examples = (N_("mostrami il gruppo 2"),)
    priority = 25
    params = ("group",)

    def match(self, req: Request):
        m = re.search(r"\b(?:mostrami|mostra|fammi vedere|vedi|chi e|show(?: me)?|who is)\s+(?:il\s+|the\s+)?"
                      r"(?:gruppo|group)\s+(\d+)", req.norm)
        return {"group": int(m.group(1))} if m else None

    async def run(self, ctx, intent: Intent) -> str:
        from ..people.face_preview import crop_faces, show

        if not str(intent.args.get("group") or "").isdigit():
            return _("Quale gruppo? Es. 'mostrami il gruppo 2' (elenco: 'persone nelle foto').")
        group = int(intent.args["group"])
        repo = ctx.people.repository
        found = repo.group(group)
        if found is None:
            return _("Non trovo il gruppo {id}. Scrivi 'persone nelle foto' per l'elenco.", id=group)
        show(await ctx.blocking(crop_faces, repo.samples(group)))
        rs = results.ResultSet.from_paths(_("gruppo {id}", id=group), repo.photos_of(group=group),
                                          ctx.intelligence.index, "volti")
        ctx.last_results = rs
        who = found.person or _("Chi è? Scrivi 'il gruppo {id} è …'", id=group)
        reply = results_reply(rs, _("🙂 Gruppo {id}: {n} foto (volti in Quick Look). {who}", id=group,
                                    n=len(rs.hits), who=who))
        return CommandResult(str(reply), {**reply.data, "group": found.__dict__})
