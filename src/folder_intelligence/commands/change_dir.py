from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, CommandResult


class ChangeDirCommand(Command):
    name = "change_dir"
    group = "sistema"
    description = N_("change_dir.changes_working_folder")
    examples = (N_("change_dir.go_documents"),)
    keywords = vocab.words("change_dir.keywords")
    priority = 25

    async def run(self, ctx, intent: Intent) -> str:
        if intent.path is None:
            return _("change_dir.current_folder_tell_me_where_go", dir=ctx.directory)
        p = ctx.resolve(intent.path)
        if not p.is_dir():
            return _("change_dir.folder_does_not_exist", path=p)
        ctx.directory = p
        ctx.pending = None
        return CommandResult(_("change_dir.ok_now_working", path=p), {"directory": str(p)})
