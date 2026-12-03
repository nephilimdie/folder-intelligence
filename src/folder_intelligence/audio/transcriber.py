"""Strategy pattern per la trascrizione del parlato (audio e video)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from .transcript import Transcript


class Transcriber(ABC):
    name = "transcriber"

    @abstractmethod
    def available(self) -> bool:
        """True se il motore è installato su questo Mac."""

    @abstractmethod
    def transcribe(self, path: Path, max_seconds: float) -> Transcript:
        """Il parlato dei primi `max_seconds` secondi (bloccante: chiamarlo in un thread)."""
