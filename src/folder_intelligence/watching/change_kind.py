"""Che tipo di modifica ha avuto un percorso."""

from __future__ import annotations

from enum import Enum


class ChangeKind(str, Enum):
    UPDATED = "updated"      # creato, modificato o arrivato con una rinomina: va (ri)letto
    REMOVED = "removed"      # cancellato o spostato via: esce dall'indice
    RESCAN = "rescan"        # macOS ha perso parte della storia: la cartella va ricontrollata tutta
