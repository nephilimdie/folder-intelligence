"""Firma visiva di un'immagine (DTO): forma (dHash 64 bit), colori (griglia 16×16 RGB), proporzioni.

Stessa firma dell'estensione image-finder (~/Progetti/image-finder-extension, image-analysis.js).
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

COLOR_GRID = 16
COLOR_BYTES = COLOR_GRID * COLOR_GRID * 3


@dataclass(frozen=True)
class ImageSignature:
    dhash: int          # 64 bit: luminosità di ogni pixel rispetto al vicino (immagine 9×8 in grigi)
    colors: bytes       # 16×16×3 valori RGB
    aspect: float       # larghezza / altezza

    @property
    def contrast(self) -> float:
        """Deviazione standard dei colori: bassa per fogli bianchi, cielo, muri (poca informazione)."""
        mean = sum(self.colors) / len(self.colors)
        return (sum((c - mean) ** 2 for c in self.colors) / len(self.colors)) ** 0.5

    def to_blob(self) -> bytes:
        return struct.pack("<Qd", self.dhash, self.aspect) + self.colors

    @classmethod
    def from_blob(cls, blob: bytes) -> "ImageSignature":
        dhash, aspect = struct.unpack("<Qd", blob[:16])
        return cls(dhash, bytes(blob[16:16 + COLOR_BYTES]), aspect)
