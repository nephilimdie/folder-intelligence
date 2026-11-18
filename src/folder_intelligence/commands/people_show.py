"""Mostra un gruppo di volti: ritagli in Quick Look e le sue foto nel box dei risultati."""

import re

from .. import results
from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, CommandResult, Request
from .results_reply import results_reply


class PeopleShowCommand(Command):
    name = "people_show"
    group = "ricerca"
    needs_folder = False
    description = N_("people_show.shows_faces_photos_recognised_group")
    examples = (N_("people_show.show_me_group_2"),)
    priority = 25
    params = ("group",)

    def match(self, req: Request):
        m = re.search(rf"\b(?:{vocab.alt('people.show')})\s+(?:(?:{vocab.alt('agenda.item_prefix')})\s+)?"
                      rf"(?:{vocab.alt('people.group')})\s+(\d+)", req.norm)
        return {"group": int(m.group(1))} if m else None

    async def run(self, ctx, intent: Intent) -> str:
        from ..people.face_preview import crop_faces, show

        if not str(intent.args.get("group") or "").isdigit():
            return _("people_show.which_group_show_me_group_2")
        group = int(intent.args["group"])
        repo = ctx.people.repository
        found = repo.group(group)
        if found is None:
            return _("common.cant_find_group_type_people", id=group)
        show(await ctx.blocking(crop_faces, repo.samples(group)))
        rs = results.ResultSet.from_paths(_("common.group", id=group), repo.photos_of(group=group),
                                          ctx.intelligence.index, N_("sources.faces"))
        ctx.last_results = rs
        who = found.person or _("people_show.who_type_group", id=group)
        reply = results_reply(rs, _("people_show.group_photos_faces_quick_look", id=group,
                                    n=len(rs.hits), who=who))
        return CommandResult(str(reply), {**reply.data, "group": found.__dict__})
