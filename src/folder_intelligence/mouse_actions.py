"""Cosa succede quando clicchi nella chat: processi da fermare, risposte, comandi utili, conversazione."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .i18n import _

if TYPE_CHECKING:
    from .tui import ChatTUI


class MouseActions:
    def __init__(self, tui: "ChatTUI") -> None:
        self.tui = tui
        self.idle_paused = False   # indicizzazione automatica in pausa (fino a ▶ o alla chiusura della chat)

    # ------------------------------------------------------------ processi
    def stop_job(self, job_id: str) -> None:
        job = self.tui.jobs.get(job_id)
        if job is None or not job.active:
            return
        self.tui.jobs.cancel(job_id)
        self.tui.write(_("tui.stopping", id=job.id, title=job.title), "warn")
        self.tui._invalidate()

    def toggle_idle(self) -> None:
        self.idle_paused = not self.idle_paused
        if self.idle_paused:
            self.tui.idle_indexer.touch()   # ferma subito il file in corso
        self.tui.write(_("mouse.idle_paused") if self.idle_paused else _("mouse.idle_resumed"), "info")
        self.tui._on_idle_change()

    def idle_button(self) -> str:
        return "▶" if self.idle_paused else "⏸"

    # ------------------------------------------------------------ conversazione e risposte
    def click_chat(self) -> None:
        """Clic nella conversazione: si torna a scrivere (o alla domanda in attesa)."""
        tui = self.tui
        if tui.confirms:
            tui.app.layout.focus(tui.confirm_window)
            tui._invalidate()
        elif not tui.settings_open:
            tui.focus_chat()

    def answer(self, index: int) -> None:
        if self.tui.confirms:
            confirm = self.tui.confirms[0]
            confirm.selected = index
            self.tui._answer(confirm.options[index][0])

    # ------------------------------------------------------------ comandi utili
    def click_tip(self, key: str) -> None:
        """Un tasto si esegue, una frase da scrivere va nella riga di input."""
        tui = self.tui
        actions = {"F3": tui.open_settings if not tui.settings_open else tui.close_settings,
                   "F4": tui.open_results, "Ctrl+T": tui.toggle_select_mode, "Ctrl+Y": tui.copy_last_reply,
                   "Esc": self._escape, "Tab": lambda: tui.results_area.focus_next(1),
                   "Ctrl+W": self._close_box}
        if key in actions:
            actions[key]()
        elif not _is_key(key):
            tui.focus_input_with(key.rstrip("…. ").strip() + " ")

    def _escape(self) -> None:
        tui = self.tui
        if tui.settings_open:
            tui.close_settings()
        elif tui.confirms:
            tui._answer(None)
        else:
            tui.focus_chat()

    def _close_box(self) -> None:
        box = self.tui.results_area.focused_box() or self.tui.results_area.active
        if box is not None:
            self.tui.results_area.close(box)


def _is_key(key: str) -> bool:
    """'Ctrl+F', '↑/↓', 'Space'… sono tasti, non frasi da scrivere."""
    return any(c in key for c in "+/↑↓←→⌘") or (len(key) <= 3 and key[:1].isupper()) or key.lower() in (
        _("tui.enter").lower(), _("tui.space").lower(), _("tui.drag").lower(), _("tui.enter_2_clicks").lower(),
        _("tui.type").lower(), _("tui.collapse_key").lower())


def handler(action) -> Any:
    from .soft_frame import clickable

    return clickable(action)
