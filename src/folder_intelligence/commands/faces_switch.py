"""Attiva, spegne o cancella il riconoscimento dei volti (dati biometrici: solo se lo chiedi)."""

import re

from ..i18n import N_, _
from ..intents import Intent
from .base import Command, Request


def enable_question(ctx) -> str:
    """Spiega cosa fa e chiede conferma; il "sì" lo attiva (usato anche da 'persone nelle foto')."""
    from ..assistant import PendingAction

    async def go() -> str:
        ctx.people.enable(True)
        return _("✅ Riconoscimento dei volti attivo. Le foto già indicizzate vengono analizzate nelle pause; "
                 "quando trovo la stessa persona in più foto ti chiedo chi è. Per cancellare tutto: 'cancella i "
                 "dati dei volti'.")

    ctx.pending = PendingAction("faces", go, _("attivare il riconoscimento dei volti"))
    return "\n".join([
        _("Il riconoscimento dei volti trova la stessa persona (o lo stesso cane o gatto) in più foto, così puoi "
          "cercare 'foto di Marco' o 'foto con Marco e Giulia'."),
        _("Tutto avviene sul Mac: le impronte dei volti restano nell'indice cifrato e nessuno viene riconosciuto "
          "per nome finché non sei tu a dirlo (anche scegliendo dai Contatti)."),
        _("Al primo uso scarico due modelli open source di OpenCV (circa 40 MB, verificati)."),
        "", _("Lo attivo? (sì/no)")])


class FacesSwitchCommand(Command):
    name = "faces_switch"
    group = "ricerca"
    needs_folder = False
    description = N_("Attiva, spegne o cancella il riconoscimento dei volti nelle foto")
    examples = (N_("attiva il riconoscimento dei volti"), N_("cancella i dati dei volti"))
    priority = 20
    explicit_only = True
    params = ("action",)
    _FACES = r"(?:riconoscimento (?:dei volti|facciale|delle persone)|face recognition|volti)"

    def match(self, req: Request):
        if re.search(r"\b(?:cancella|elimina|dimentica|delete|forget)\b.*\b(?:dati dei volti|volti|faces|face data)",
                     req.norm):
            return {"action": "forget"}
        if re.search(rf"\b(?:attiva|abilita|accendi|enable|turn on)\b.*{self._FACES}", req.norm):
            return {"action": "on"}
        if re.search(rf"\b(?:disattiva|spegni|disabilita|disable|turn off)\b.*{self._FACES}", req.norm):
            return {"action": "off"}
        return None

    def preview(self, ctx, intent: Intent) -> str:
        return {"on": _("Attivo il riconoscimento dei volti"), "off": _("Spengo il riconoscimento dei volti"),
                "forget": _("Cancello i dati dei volti")}.get(intent.args.get("action"), _(self.description))

    async def run(self, ctx, intent: Intent) -> str:
        from ..assistant import PendingAction

        action = intent.args.get("action")
        if action == "on":
            return enable_question(ctx)
        if action == "off":
            ctx.people.enable(False)
            return _("Riconoscimento dei volti spento: non cerco più volti nelle foto nuove. I nomi già dati restano; "
                     "per cancellarli: 'cancella i dati dei volti'.")

        async def forget() -> str:
            n = ctx.people.forget_all()
            return _("🗑 Cancellati {n} volti e tutti i nomi. Le foto non sono state toccate.", n=n)

        ctx.pending = PendingAction("forget_faces", forget, _("cancellare i dati dei volti"))
        return _("Cancello tutte le impronte dei volti e i nomi che hai dato (le foto restano). Procedo? (sì/no)")
