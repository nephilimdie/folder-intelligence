"""Risposte comuni dei comandi sui risultati: elenco per la chat + dati per il box."""

from pathlib import Path

from .. import results
from ..i18n import _
from .base import CommandResult


def _no_results() -> str:
    return _("Prima fai una ricerca, es. 'cerca la ricevuta dell'hotel'.")


def results_reply(rs: results.ResultSet, headline: str) -> CommandResult:
    """Risposta con l'elenco (chat classica) e i dati per il riquadro Risultati."""
    visible = rs.visible()
    lines = [headline]
    for h in visible[:15]:
        lines.append(f"  • {h.title}  ({Path(h.path).parent.name}/{h.name})")
    if len(visible) > 15:
        lines.append(_("  … e altri {n}", n=len(visible) - 15))
    return CommandResult("\n".join(lines), {"results": rs.to_dict(), "open_results": True,
                                            "summary": headline})


def follow_up_reply(rs: results.ResultSet, text: str) -> CommandResult:
    """La frase continua la ricerca in corso: la si applica a quella e si dice cosa è cambiato."""
    from datetime import datetime

    from ..search_followup import modifiers

    rs.refine(text)
    visible = rs.visible()
    head = _("Sempre sulla ricerca «{query}» ({filters}).", query=rs.query, filters=rs.filters.describe() or "—")
    if visible and "recent" in modifiers(text.lower()):
        newest = visible[0]
        head += " " + _("Il più recente: «{title}», del {date}.", title=newest.title,
                        date=newest.when.strftime("%d/%m/%Y"))
        if newest.when.year < datetime.now().year - 2:
            head += " " + _("Se ne hai uno più nuovo forse è in una cartella non ancora indicizzata (es. la "
                            "libreria di Foto o iCloud Drive): dimmi dove e lo cerco lì.")
    head += "\n" + _("Per cercare altro: 'nuova ricerca'.")
    return results_reply(rs, head)
