"""Strategy pattern per l'analisi delle foto (scena, persone, animali, volti)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from .photo_reading import PhotoReading


class PhotoAnalyzer(ABC):
    @abstractmethod
    async def available(self) -> bool:
        """True se l'analisi è possibile su questo Mac."""

    @abstractmethod
    async def analyze(self, image: Path) -> PhotoReading:
        """Fatti e volti della foto (vuoto se non riesce: mai eccezioni)."""
