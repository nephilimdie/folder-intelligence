"""Perché un file non viene rinominato."""

from __future__ import annotations

from enum import Enum

from ..i18n import N_, _

_LABELS = {"clear": N_("skip_reason.name_already_clear"), "unread": N_("skip_reason.content_not_understood_yet_index_folder"),
           "same": N_("skip_reason.name_already_fine"),
           "weak": N_("skip_reason.dont_know_enough_about_content")}


class SkipReason(str, Enum):
    CLEAR_NAME = "clear"       # il nome dice già cosa è
    NOT_UNDERSTOOD = "unread"  # contenuto non ancora capito dall'AI
    SAME_NAME = "same"         # il nome proposto è quello attuale
    NOT_ENOUGH = "weak"        # letto, ma solo etichette generiche (es. una foto senza descrizione)

    @property
    def label(self) -> str:
        return _(_LABELS[self.value])
