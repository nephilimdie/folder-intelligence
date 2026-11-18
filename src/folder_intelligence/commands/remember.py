import re

from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, CommandResult, Request


# frasi informative ("ricordati CHE le bollette…"): restano note. Tutto il resto è una cosa da fare.
_INFO_RE = re.compile(rf"\b({vocab.alt('remember.info')})\b", re.I)
_PREFIX_RE = re.compile(rf"^.*?({vocab.alt('remember.prefix')})\s*:?\s*", re.I)
_POLITE_RE = re.compile(rf"[\s,]*({vocab.alt('common.polite')})[\s?!.]*$", re.I)


def _ai_due(given: str):
    """Data proposta dall'AI, se valida e non nel passato."""
    from datetime import date, datetime

    if not given:
        return None
    try:
        when = datetime.fromisoformat(given) if "T" in given or " " in given.strip() else date.fromisoformat(given[:10])
    except ValueError:
        return None
    return when if (when.date() if isinstance(when, datetime) else when) >= date.today() else None


class RememberCommand(Command):
    name = "remember"
    group = "memoria"
    needs_folder = False
    description = N_("remember.saves_reminder_agenda_date_time_6")
    examples = (N_("remember.remind_me_sort_out_photos"), N_("common.remind_me_pay_rent_friday_10"))
    keywords = vocab.words("remember.keywords")
    priority = 20
    params = ("text", "due")
    param_docs = {"text": "the thing to remember, without the date/time words",
                  "due": "due date YYYY-MM-DD or YYYY-MM-DDTHH:MM, only if the user gives one"}

    def match(self, req: Request):
        if not req.has(*self.keywords):
            return None
        note = _PREFIX_RE.sub("", req.text, count=1).strip()
        return {"text": note or req.text, "todo": not _INFO_RE.search(req.text), "path": None}

    async def run(self, ctx, intent: Intent) -> str:
        from .. import agenda
        from ..dates import parse_when

        raw = str(intent.args.get("text", "")).strip()
        note = _POLITE_RE.sub("", _PREFIX_RE.sub("", raw, count=1)).strip(" ?!.") or raw
        if not note:
            return _("remember.what_should_remember")
        await ctx.memory.save("note", note, {"directory": str(ctx.directory)})
        # una nota solo se la frase era informativa ("ricordati che …"); altrimenti va in agenda
        if intent.args.get("todo") is False or _INFO_RE.search(raw):
            return _("remember.okll_remember", note=note)
        # la data la decide l'interprete dell'app, che sa che giorno è oggi; quella proposta dall'AI vale
        # solo se la frase non ne ha una, e mai se è già passata (il modello non conosce la data di oggi)
        when, what = parse_when(note, default_hours=None)
        if when is None:
            when = _ai_due(str(intent.args.get("due") or "").strip())
        if when is None:
            when, what = parse_when(note)
        item = agenda.add(what or note, when)
        msg = _("remember.added_agenda", id=item.id, text=item.text,
                when=agenda.format_due(item.when))
        cal = await ctx.blocking(agenda.calendar_add, item)  # evento nel Calendario del Mac
        if cal:
            msg += "\n" + cal
        if item.status() == "overdue":  # "… ieri": lo salviamo, ma lo diciamo
            msg += "\n" + _("remember.note_date_has_already_passed_change", id=item.id)
        return CommandResult(msg, {"item": item.to_dict()})
