"""Chi c'è nelle tue foto: persone con un nome e gruppi ancora da riconoscere."""

from ..i18n import N_, _
from ..intents import Intent
from .base import Command, CommandResult, Request
from .faces_switch import enable_question


class PeopleOverviewCommand(Command):
    name = "people"
    group = "ricerca"
    needs_folder = False
    description = N_("Persone e animali riconosciuti nelle foto, e gruppi a cui dare un nome")
    examples = (N_("chi c'è nelle mie foto?"), N_("persone nelle foto"))
    priority = 30
    keywords = ("persone nelle foto", "chi c'e nelle", "chi ce nelle", "riconosci le persone", "volti nelle foto",
                "persone riconosciute", "people in my photos", "who is in my photos")

    def match(self, req: Request):
        return {} if req.has(*self.keywords) else None

    async def run(self, ctx, intent: Intent) -> str:
        people = ctx.people
        if not people.enabled:
            return enable_question(ctx)
        known, groups = people.people(), people.groups_to_name()
        lines = []
        if known:
            lines.append(_("Persone e animali con un nome:"))
            lines += ["  • " + p.name + "  " + _("({n} foto)", n=p.photos) for p in known]
        if groups:
            lines.append(_("Da riconoscere (stessa persona o animale in più foto):"))
            lines += ["  • " + _("gruppo {id}", id=g.id) + " — " + _("{n} foto", n=g.photos)
                      + (" 🐾" if g.kind.is_pet else "") for g in groups]
            lines.append(_("Per vederlo: 'mostrami il gruppo {id}'. Per dargli un nome: 'il gruppo {id} è Marco "
                           "Rossi' (cerco il nome nei Contatti).", id=groups[0].id))
        pending = people.pending()
        if pending:
            lines.append(_("⏳ Foto ancora da analizzare: {n} (lo faccio nelle pause).", n=pending))
        if not lines:
            lines.append(_("Non ho ancora trovato volti: indicizza una cartella di foto o aspetta le pause."))
        return CommandResult("\n".join(lines), {"people": [p.__dict__ for p in known],
                                                "groups": [g.__dict__ for g in groups], "pending": pending})
