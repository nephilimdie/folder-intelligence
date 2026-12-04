"""Risposte comuni dei comandi sui risultati: elenco per la chat + dati per il box."""

from pathlib import Path

from .. import results
from ..i18n import N_, _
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
    if visible and visible[0].amount is not None and set(wanted) & {"expensive", "cheap"}:
        top = visible[0]
        key = N_("results_reply.highest") if "expensive" in wanted else N_("results_reply.lowest")
        head += " " + _(key, title=top.title or top.name, amount=f"{top.amount:,.2f} €".replace(",", "X")
                        .replace(".", ",").replace("X", "."))
    if visible and "recent" in wanted:
        newest = visible[0]
        head += " " + _("results_reply.most_recent", title=newest.title,
                        date=newest.when.strftime("%d/%m/%Y"))
        if newest.when.year < datetime.now().year - 2:
            head += " " + _("results_reply.if_have_newer_one_may_folder")
    head += "\n" + _("results_reply.look_something_else_new_search")
    return results_reply(rs, head)
