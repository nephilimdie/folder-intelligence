"""Sposta nel Cestino le copie duplicate (con conferma, ricontrollo e annullamento)."""

from ..i18n import N_, _
from ..intents import Intent
from ..models import format_size
from .base import Command, CommandResult, Request
from .duplicates import DUP_WORDS, _BARE_DELETE, duplicates_scan


class DedupeCommand(Command):
    name = "dedupe"
    group = "organizzazione"
    description = N_("Sposta nel Cestino le copie duplicate (con conferma e audit)")
    examples = (N_("cancella i duplicati"),)
    priority = 30
    destructive = True

    def match(self, req: Request):
        is_delete = req.has("cancella", "elimina", "rimuovi", "butta", "cestina", "pulisci", "delete", "remove",
                            "trash", "clean up", "get rid of")
        if is_delete and req.has(*DUP_WORDS):
            return {}
        if _BARE_DELETE.fullmatch(req.norm.strip(" ?!.")):
            return {}
        return None

    async def run(self, ctx, intent: Intent) -> str:
        from .. import organizer

        scan = await duplicates_scan(ctx, intent.path)
        if not scan.duplicates:
            return _("Non ci sono duplicati da rimuovere. ✅")
        plan = organizer.plan_dedupe(scan.duplicates, scan.root)
        ctx.pending = plan
        lines = [_("Sposterò nel Cestino {n} copie ({size}), tenendo un originale per ogni gruppo:",
                   n=len(plan), size=format_size(scan.wasted_bytes))]
        lines += [f"  🚮 {self.rel(m.src, scan.root)}" for m in plan.moves[:15]]
        if len(plan) > 15:
            lines.append(_("  … e altri {n} file", n=len(plan) - 15))
        lines.append(_("Prima di spostare ogni copia ricontrollo che sia ancora identica all'originale."))
        lines.append("\n" + _("Confermi? (sì/no) — potrai sempre annullare con 'annulla l'ultima operazione'."))
        return CommandResult("\n".join(lines), {"plan": {"kind": "dedupe", "count": len(plan),
                             "moves": [{"src": m.src, "dst": m.dst} for m in plan.moves]}})
