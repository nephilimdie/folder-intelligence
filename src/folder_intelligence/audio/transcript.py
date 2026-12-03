"""Trascrizione di un file audio o video (DTO)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Transcript:
    text: str
    language: str = ""        # lingua riconosciuta ("it", "en"…)
    seconds: float = 0.0      # secondi di audio trascritti
    engine: str = ""

    @property
    def empty(self) -> bool:
        return not self.text.strip()
