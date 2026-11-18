"""Sposta nel Cestino le copie duplicate (con conferma, ricontrollo e annullamento)."""

from ..i18n import N_, _
from ..intents import Intent
from ..models import format_size
from .. import vocab
from .base import Command, CommandResult, Request
from .duplicates import DUP_WORDS, _BARE_DELETE, duplicates_scan


class DedupeCommand(Command):
    name = "dedupe"
    group = "organizzazione"
    description = N_("dedupe.moves_duplicate_copies_trash_confirmation_audit")
    examples = (N_("dedupe.delete_duplicates"),)
    priority = 30
    destructive = True

    def match(self, req: Request):
        is_delete = req.has(*vocab.words("dedupe.delete"))
        if is_delete and req.has(*DUP_WORDS):
            return {}
        if _BARE_DELETE.fullmatch(req.norm.strip(" ?!.")):
            return {}
        return None

    async def run(self, ctx, intent: Intent) -> str:
        from .. import organizer

        scan = await duplicates_scan(ctx, intent.path)
        if not scan.duplicates:
            return _("dedupe.there_are_no_duplicates_remove")
        plan = organizer.plan_dedupe(scan.duplicates, scan.root)
        ctx.pending = plan
        lines = [_("dedupe.will_move_copies_trash_keeping_one",
                   n=len(plan), size=format_size(scan.wasted_bytes))]
        lines += [f"  🚮 {self.rel(m.src, scan.root)}" for m in plan.moves[:15]]
        if len(plan) > 15:
            lines.append(_("dedupe.more_files", n=len(plan) - 15))
        lines.append(_("dedupe.before_moving_each_copy_check_again"))
        lines.append("\n" + _("dedupe.confirm_yes_no_can_always_undo"))
        return CommandResult("\n".join(lines), {"plan": {"kind": "dedupe", "count": len(plan),
                             "moves": [{"src": m.src, "dst": m.dst} for m in plan.moves]}})
