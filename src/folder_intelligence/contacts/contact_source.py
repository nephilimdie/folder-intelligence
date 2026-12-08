"""Una fonte di contatti (strategia): i Contatti del Mac, un file importato…"""

from __future__ import annotations

from typing import Protocol

from .contact import Contact


class ContactSource(Protocol):
    def contacts(self) -> list[Contact]:
        """I contatti di questa fonte; [] se non disponibili (permesso negato, nulla importato)."""
        ...
