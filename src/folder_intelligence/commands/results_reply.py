"""Risposte comuni dei comandi sui risultati: elenco per la chat + dati per il box."""

from pathlib import Path

from .. import results
from ..i18n import N_, _
from ..results.money import money
from .base import CommandResult


def _no_results() -> str:
    return _("results_reply.search_something_first_search_hotel_receipt")


def results_reply(rs: results.ResultSet, headline: str) -> CommandResult:
    """Risposta con l'elenco (chat classica) e i dati per il riquadro Risultati."""
    visible = rs.visible()
    lines = [headline]
    for h in visible[:15]:
        lines.append(f"  • {h.title}  ({Path(h.path).parent.name}/{h.name})")
    if len(visible) > 15:
        lines.append(_("common.more", n=len(visible) - 15))
    return CommandResult("\n".join(lines), {"results": rs.to_dict(), "open_results": True,
                                            "summary": headline})


def follow_up_reply(rs: results.ResultSet, text: str) -> CommandResult:
    """La frase continua la ricerca in corso: la si applica a quella e si dice cosa è cambiato."""
    from datetime import datetime

    from ..search_followup import modifiers

    rs.refine(text)
    visible = rs.visible()
    head = _("results_reply.still_search", query=rs.query, filters=rs.filters.describe() or "—")
    wanted = modifiers(text.lower())
    answer = app_answer(rs, wanted)
    if visible and visible[0].amount is not None and set(wanted) & {"expensive", "cheap"}:
        top = visible[0]
        key = N_("results_reply.highest") if "expensive" in wanted else N_("results_reply.lowest")
        head += " " + _(key, title=top.title or top.name, amount=money(top.amount))
    if visible and "recent" in wanted:
        newest = visible[0]
        head += " " + _("results_reply.most_recent", title=newest.title,
                        date=newest.when.strftime("%d/%m/%Y"))
        if newest.when.year < datetime.now().year - 2:
            head += " " + _("results_reply.if_have_newer_one_may_folder")
    head += "\n" + _("results_reply.look_something_else_new_search")
    reply = results_reply(rs, head)
    reply.data["reply"] = answer
    return reply


def app_answer(rs: results.ResultSet, wanted: list[str]) -> str:
    """La risposta dell'app a una domanda di seguito: prima il fatto chiesto, poi cosa resta.
    "La più cara è «Fattura CDI»: 51,00 €. Gli altri 4 file seguono per importo." """
    visible = rs.visible()
    if not visible:
        return _("results_reply.app_none", filters=rs.filters.describe() or "—")
    top, others = visible[0], len(visible) - 1
    if set(wanted) & {"expensive", "cheap"}:
        if top.amount is None:
            return _("results_reply.app_no_amounts", n=len(visible))
        key = N_("results_reply.app_expensive") if "expensive" in wanted else N_("results_reply.app_cheap")
        fact = _(key, title=top.title or top.name, amount=money(top.amount))
        rest = N_("results_reply.app_rest_by_amount_one") if others == 1 else N_("results_reply.app_rest_by_amount")
    elif set(wanted) & {"recent", "old"}:
        key = N_("results_reply.app_recent") if "recent" in wanted else N_("results_reply.app_old")
        fact = _(key, title=top.title or top.name, date=top.when.strftime("%d/%m/%Y"))
        rest = N_("results_reply.app_rest_by_date_one") if others == 1 else N_("results_reply.app_rest_by_date")
    else:
        return _("results_reply.app_filtered", n=len(visible), filters=rs.filters.describe() or "—")
    return fact + (" " + _(rest, n=others) if others else "")
