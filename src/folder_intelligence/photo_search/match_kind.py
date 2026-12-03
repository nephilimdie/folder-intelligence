"""Perché due immagini corrispondono."""

from __future__ import annotations

from enum import Enum


class MatchKind(str, Enum):
    SAME = "same"            # la stessa foto (anche ridimensionata, ricompressa, convertita)
    CROP = "crop"            # una è un ritaglio dell'altra
    GEOMETRIC = "geometric"  # stessa scena confermata da OpenCV (ruotata, screenshot, foto dello schermo)
    CONTENT = "content"      # foto diversa ma con lo stesso contenuto (descrizione, scena)
