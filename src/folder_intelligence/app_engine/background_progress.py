"""Il lavoro in background come lo vede l'app: cosa sta facendo e quanto manca, con numeri veri.

L'indicizzazione automatica lavora a blocchi e dice solo quanti file mancano; qui si ricorda quanti
ne mancavano all'inizio di ogni lavoro, così la barra avanza da 0 al totale invece di ripartire a
ogni blocco."""

from __future__ import annotations

from typing import Any

from ..i18n import N_, _

LABELS = {
    "scan": N_("app.background_scan"),
    "saved": N_("app.background_saved"),
    "enrich": N_("app.background_enrich"),
    "people": N_("app.background_people"),
    "photos": N_("app.background_photos"),
    "vectors": N_("app.background_vectors"),
}
SAME_WORK = {"enrich-next": "enrich"}   # tra un blocco e l'altro è lo stesso lavoro


class BackgroundProgress:
    def __init__(self) -> None:
        self._start: dict[str, int] = {}

    def of(self, state: dict[str, Any]) -> dict[str, Any] | None:
        """{"phase", "label", "done", "total"} o None quando non sta lavorando."""
        phase = SAME_WORK.get(str(state.get("phase", "")), str(state.get("phase", "")))
        if phase not in LABELS:
            return None
        label = _(LABELS[phase], folder=state.get("folder") or "")
        remaining = state.get("remaining")
        if remaining is None:   # controlla le cartelle: non sa ancora quanti file
            return {"phase": phase, "label": label, "done": None, "total": None}
        remaining = max(0, int(remaining) - int(state.get("done") or 0) if phase == "enrich" else int(remaining))
        start = max(self._start.get(phase, 0), remaining)
        if remaining == 0:
            self._start.pop(phase, None)
        else:
            self._start[phase] = start
        return {"phase": phase, "label": label, "done": start - remaining, "total": start}
