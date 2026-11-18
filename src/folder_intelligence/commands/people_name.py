"""Dà un nome a un gruppo di volti ("il gruppo 3 è Marco Rossi"), collegandolo ai Contatti."""

import re

from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, Request


class PeopleNameCommand(Command):
    name = "people_name"
    group = "ricerca"
    needs_folder = False
    description = N_("people_name.names_person_animal_recognised_photos")
    examples = (N_("people_name.group_3_marco_rossi"),)
    priority = 25
    explicit_only = True
    params = ("group", "name")

    def match(self, req: Request):
        group = vocab.alt("people.group")
        m = re.search(rf"\b(?:{group})\s+(\d+)\s*(?:{vocab.alt('people.is')})\s+(.+?)\s*[.!]?$", req.text, re.I) \
            or re.search(rf"\b(?:{vocab.alt('people.name_verbs')})\s+(?:(?:{vocab.alt('agenda.item_prefix')})\s+)?"
                         rf"(?:{group})\s+(\d+)\s+(?:(?:{vocab.alt('people.as')})\s+)?(.+?)\s*[.!]?$", req.text, re.I)
        return {"group": int(m.group(1)), "name": m.group(2).strip(" «»\"'")} if m else None

    def preview(self, ctx, intent: Intent) -> str:
        return _("people_name.ll_name_group", name=intent.args.get("name") or "?",
                 id=intent.args.get("group") or "?")

    async def run(self, ctx, intent: Intent) -> str:
        if not str(intent.args.get("group") or "").isdigit():
            return _("people_name.which_group_group_3_marco_rossi")
        group, name = int(intent.args["group"]), str(intent.args.get("name") or "").strip()
        if not name:
            return _("people_name.what_name_group_marco_rossi", id=group)
        result = ctx.people.name_group(group, name)
        if result is None:
            return _("common.cant_find_group_type_people", id=group)
        person, linked = result
        msg = _("people_name.done_group_photos", id=group, name=person.name,
                n=len(ctx.people.repository.photos_of([person.id])))
        if linked:
            msg += " " + _("people_name.linked_mac_contact", name=person.name)
        return msg + "\n" + _("people_name.now_can_type_photos_photos",
                              first=person.name.split()[0])
