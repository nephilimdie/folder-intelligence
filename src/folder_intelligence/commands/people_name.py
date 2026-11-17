"""Dà un nome a un gruppo di volti ("il gruppo 3 è Marco Rossi"), collegandolo ai Contatti."""

import re

from ..i18n import N_, _
from ..intents import Intent
from .base import Command, Request


class PeopleNameCommand(Command):
    name = "people_name"
    group = "ricerca"
    needs_folder = False
    description = N_("Dà un nome a una persona o un animale riconosciuto nelle foto")
    examples = (N_("il gruppo 3 è Marco Rossi"),)
    priority = 25
    explicit_only = True
    params = ("group", "name")

    def match(self, req: Request):
        m = re.search(r"\b(?:gruppo|group)\s+(\d+)\s*(?:e|è|=|:|si chiama|is|sono)\s+(.+?)\s*[.!]?$", req.text, re.I) \
            or re.search(r"\b(?:chiama|rinomina|name)\s+(?:il\s+)?(?:gruppo|group)\s+(\d+)\s+(?:come\s+|as\s+)?(.+?)"
                         r"\s*[.!]?$", req.text, re.I)
        return {"group": int(m.group(1)), "name": m.group(2).strip(" «»\"'")} if m else None

    def preview(self, ctx, intent: Intent) -> str:
        return _("Do il nome «{name}» al gruppo {id}", name=intent.args.get("name") or "?",
                 id=intent.args.get("group") or "?")

    async def run(self, ctx, intent: Intent) -> str:
        if not str(intent.args.get("group") or "").isdigit():
            return _("Quale gruppo? Es. 'il gruppo 3 è Marco Rossi' (elenco: 'persone nelle foto').")
        group, name = int(intent.args["group"]), str(intent.args.get("name") or "").strip()
        if not name:
            return _("Come si chiama? Es. 'il gruppo {id} è Marco Rossi'.", id=group)
        result = ctx.people.name_group(group, name)
        if result is None:
            return _("Non trovo il gruppo {id}. Scrivi 'persone nelle foto' per l'elenco.", id=group)
        person, linked = result
        msg = _("🙂 Fatto: il gruppo {id} è {name} ({n} foto).", id=group, name=person.name,
                n=len(ctx.people.repository.photos_of([person.id])))
        if linked:
            msg += " " + _("Collegato al contatto «{name}» del Mac.", name=person.name)
        return msg + "\n" + _("Ora puoi scrivere 'foto di {first}' o 'foto con {first} e …'.",
                              first=person.name.split()[0])
