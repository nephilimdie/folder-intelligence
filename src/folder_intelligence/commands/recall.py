from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, CommandResult


class RecallCommand(Command):
    name = "recall"
    group = "memoria"
    needs_folder = False
    description = N_("recall.shows_what_remember_notes_past_operations")
    examples = (N_("recall.what_do_remember"),)
    keywords = vocab.words("recall.keywords")
    priority = 22
    params = ("query",)

    def match(self, req):
        return {"query": req.text, "path": None} if req.has(*self.keywords) else None

    async def run(self, ctx, intent: Intent) -> str:
        query = str(intent.args.get("query", ""))
        items = await ctx.memory.query(query) if query else []
        if not items:
            items = await ctx.memory.recent(8)
        if not items:
            return _("recall.memory_empty")
        lines = [_("recall.here_what_remember")]
        for it in items:
            when = it.get("created_at", "")[:16].replace("T", " ")
            lines.append(f"  • [{it.get('kind', '?')}] {it.get('text', '')}" + (f"  ({when})" if when else ""))
        return CommandResult("\n".join(lines), {"items": items})
