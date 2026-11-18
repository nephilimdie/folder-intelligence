from .. import audit
from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, CommandResult


class HistoryCommand(Command):
    name = "history"
    group = "organizzazione"
    needs_folder = False
    description = N_("history.audit_history_all_changes_files")
    examples = (N_("history.show_history"),)
    keywords = vocab.words("history.keywords")
    priority = 21

    async def run(self, ctx, intent: Intent) -> str:
        ops = audit.operations()
        if not ops:
            return _("history.no_file_changes_recorded_so_far")
        labels = {"organize": _("history.organize"), "dedupe": _("history.remove_duplicates")}
        lines = [_("history.history_file_changes_audit")]
        for i, op in enumerate(ops[:15], 1):
            when = op.ts.replace("T", " ")[:16]
            lines.append(f"  [{i}] {when}  {op.id}  {labels.get(op.kind, op.kind):<18} "
                         f"{len(op.moves):>4} file  {op.status_label:<18} {op.root}")
        if len(ops) > 15:
            lines.append(_("history.more_operations", n=len(ops) - 15))
        lines.append("\n" + _("history.restore_one_undo_operation_2_undo"))
        return CommandResult("\n".join(lines), {"operations": [o.to_dict() for o in ops]})
