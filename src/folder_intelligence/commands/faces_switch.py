"""Attiva, spegne o cancella il riconoscimento dei volti (dati biometrici: solo se lo chiedi)."""

import re

from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, Request


def enable_question(ctx) -> str:
    """Spiega cosa fa e chiede conferma; il "sì" lo attiva (usato anche da 'persone nelle foto')."""
    from ..assistant import PendingAction

    async def go() -> str:
        ctx.people.enable(True)
        return _("faces_switch.face_recognition_photos_already_indexed_are")

    ctx.pending = PendingAction("faces", go, _("faces_switch.turn_face_recognition_2"))
    return "\n".join([
        _("faces_switch.face_recognition_finds_same_person_same"),
        _("faces_switch.everything_happens_mac_face_prints_stay"),
        _("faces_switch.first_use_download_two_open_source"),
        "", _("faces_switch.shall_turn_yes_no")])


class FacesSwitchCommand(Command):
    name = "faces_switch"
    group = "ricerca"
    needs_folder = False
    description = N_("faces_switch.turns_face_recognition_photos_off_deletes")
    examples = (N_("faces_switch.turn_face_recognition"), N_("faces_switch.delete_face_data"))
    priority = 20
    explicit_only = True
    params = ("action",)
    _FACES = rf"(?:{vocab.alt('faces.feature')})"

    def match(self, req: Request):
        if re.search(rf"\b(?:{vocab.alt('faces.forget')})\b.*\b(?:{vocab.alt('faces.data')})", req.norm):
            return {"action": "forget"}
        if re.search(rf"\b(?:{vocab.alt('faces.on')})\b.*{self._FACES}", req.norm):
            return {"action": "on"}
        if re.search(rf"\b(?:{vocab.alt('faces.off')})\b.*{self._FACES}", req.norm):
            return {"action": "off"}
        return None

    def preview(self, ctx, intent: Intent) -> str:
        return {"on": _("faces_switch.ll_turn_face_recognition"), "off": _("faces_switch.ll_turn_off_face_recognition"),
                "forget": _("faces_switch.ll_delete_face_data")}.get(intent.args.get("action"), _(self.description))

    async def run(self, ctx, intent: Intent) -> str:
        from ..assistant import PendingAction

        action = intent.args.get("action")
        if action == "on":
            return enable_question(ctx)
        if action == "off":
            ctx.people.enable(False)
            return _("faces_switch.face_recognition_off_no_longer_look")

        async def forget() -> str:
            n = ctx.people.forget_all()
            return _("faces_switch.deleted_faces_all_names_photos_were", n=n)

        ctx.pending = PendingAction("forget_faces", forget, _("faces_switch.delete_face_data_2"))
        return _("faces_switch.ll_delete_all_face_prints_names")
