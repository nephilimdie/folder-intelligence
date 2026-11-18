import re

from .. import agenda
from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, CommandResult, Request

_REF = r"#?\s*(\d{1,4})"


def item_line(item: agenda.Item) -> str:
    when = agenda.format_due(item.when)
    mark = {"overdue": "❗ ", "today": "🔔 ", "done": "✅ "}.get(item.status(), "• ")
    return f"  {mark}#{item.id}  " + (f"{when} — " if when else "") + item.text


class AgendaCommand(Command):
    name = "agenda"
    group = "memoria"
    needs_folder = False
    description = N_("agenda.shows_agenda_things_do_their_date")
    examples = (N_("common.what_do_have_do"), N_("agenda.show_agenda"))
    keywords = vocab.words("agenda.keywords")
    priority = 18

    def match(self, req: Request):
        if req.search(rf"\b({vocab.alt('agenda.not_listing')})\b"):
            return None  # aggiungere o togliere voci sono altri comandi
        return {} if req.has(*self.keywords) else None

    async def run(self, ctx, intent: Intent) -> str:
        todo = agenda.pending()
        done = agenda.recently_done()
        if not todo and not done:
            return CommandResult(_("agenda.agenda_empty_add_something_remind_me"),
                                 {"items": []})
        lines = [_("agenda.agenda")]
        lines += [item_line(i) for i in todo] or [_("agenda.nothing_do")]
        if done:
            lines.append(_("agenda.recently_done"))
            lines += [item_line(i) for i in done]
        lines.append("\n" + _("agenda.done_2_marks_done_delete_reminder"))
        return CommandResult("\n".join(lines), {"items": [i.to_dict() for i in todo + done]})


class AgendaDoneCommand(Command):
    name = "agenda_done"
    group = "memoria"
    needs_folder = False
    description = N_("agenda.marks_agenda_item_done_reopens")
    examples = (N_("agenda.done_2"),)
    priority = 17
    params = ("ref", "done")

    def match(self, req: Request):
        norm = req.norm.strip(" .!")
        m = req.search(rf"^(?:{vocab.alt('agenda.done')})\s+(?:(?:{vocab.alt('agenda.item_prefix')})\s+)?{_REF}"
                       rf"(?:\s+(?:{vocab.alt('agenda.as_done')}))?$")
        if m:
            return {"ref": m.group(1), "done": True, "path": None}
        m = re.search(rf"^(?:{vocab.alt('agenda.reopen')})\s+{_REF}$", norm)
        if m:
            return {"ref": m.group(1), "done": False, "path": None}
        return None

    async def run(self, ctx, intent: Intent) -> str:
        ref = intent.args.get("ref")
        done = intent.args.get("done", True) not in (False, "false", "0")
        item = agenda.set_done(ref, done) if ref is not None else None
        if item is None:
            return _("agenda.there_no_item_agenda_type_agenda", ref=ref)
        await ctx.blocking(agenda.calendar_done, item)
        msg = (_("agenda.done", text=item.text) if done else _("agenda.reopened", text=item.text))
        return CommandResult(msg, {"item": item.to_dict()})


class AgendaRemoveCommand(Command):
    name = "agenda_remove"
    group = "memoria"
    needs_folder = False
    description = N_("agenda.removes_item_agenda")
    examples = (N_("agenda.delete_reminder_2"),)
    priority = 16
    params = ("ref",)
    destructive = False

    def match(self, req: Request):
        m = req.search(rf"\b(?:{vocab.alt('common.delete')})\s+(?:(?:{vocab.alt('agenda.item_prefix')})\s+)?"
                       rf"(?:{vocab.alt('agenda.item_nouns')})\s+{_REF}\b")
        if m:
            return {"ref": m.group(1), "path": None}
        m = req.search(rf"\b(?:{vocab.alt('common.delete')})\s+{_REF}\s+(?:{vocab.alt('agenda.from_agenda')})\b")
        return {"ref": m.group(1), "path": None} if m else None

    async def run(self, ctx, intent: Intent) -> str:
        ref = intent.args.get("ref")
        item = agenda.remove(ref) if ref is not None else None
        if item is None:
            return _("agenda.there_no_item_agenda_type_agenda", ref=ref)
        await ctx.blocking(agenda.calendar_remove, item)
        return CommandResult(_("agenda.removed_agenda", text=item.text), {"removed": item.to_dict()})

