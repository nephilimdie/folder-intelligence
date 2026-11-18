"""Chi c'è nelle tue foto: persone con un nome e gruppi ancora da riconoscere."""

from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, CommandResult, Request
from .faces_switch import enable_question


class PeopleOverviewCommand(Command):
    name = "people"
    group = "ricerca"
    needs_folder = False
    description = N_("people_overview.people_animals_recognised_photos_groups_name")
    examples = (N_("people_overview.who_my_photos"), N_("people_overview.people_my_photos"))
    priority = 30
    keywords = vocab.words("people.keywords")

    def match(self, req: Request):
        return {} if req.has(*self.keywords) else None

    async def run(self, ctx, intent: Intent) -> str:
        people = ctx.people
        if not people.enabled:
            return enable_question(ctx)
        known, groups = people.people(), people.groups_to_name()
        lines = []
        if known:
            lines.append(_("people_overview.people_animals_name"))
            lines += ["  • " + p.name + "  " + _("people_overview.photos", n=p.photos) for p in known]
        if groups:
            lines.append(_("people_overview.recognise_same_person_animal_several_photos"))
            lines += ["  • " + _("common.group", id=g.id) + " — " + _("people_overview.photos_2", n=g.photos)
                      + (" 🐾" if g.kind.is_pet else "") for g in groups]
            lines.append(_("people_overview.see_show_me_group_name_group", id=groups[0].id))
        pending = people.pending()
        if pending:
            lines.append(_("people_overview.photos_still_analyse_do_during_breaks", n=pending))
        if not lines:
            lines.append(_("people_overview.havent_found_faces_yet_index"))
        return CommandResult("\n".join(lines), {"people": [p.__dict__ for p in known],
                                                "groups": [g.__dict__ for g in groups], "pending": pending})
