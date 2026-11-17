"""Perché un file non viene rinominato."""

from __future__ import annotations

from enum import Enum

from ..i18n import N_, _

_LABELS = {"clear": N_("il nome è già chiaro"), "unread": N_("contenuto non ancora capito (indicizza la cartella)"),
           "same": N_("il nome va già bene")}


class SkipReason(str, Enum):
    CLEAR_NAME = "clear"       # il nome dice già cosa è
    NOT_UNDERSTOOD = "unread"  # contenuto non ancora capito dall'AI
    SAME_NAME = "same"         # il nome proposto è quello attuale

    @property
    def label(self) -> str:
        return _(_LABELS[self.value])
