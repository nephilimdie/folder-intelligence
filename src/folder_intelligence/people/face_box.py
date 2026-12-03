"""Rettangolo di un volto nella foto, in frazioni della foto (0..1, origine in alto a sinistra)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FaceBox:
    x: float
    y: float
    w: float
    h: float

    def to_list(self) -> list[float]:
        # float(): OpenCV dà numeri numpy (float32) che il JSON non sa salvare
        return [round(float(v), 4) for v in (self.x, self.y, self.w, self.h)]

    @classmethod
    def from_list(cls, values: list[float]) -> "FaceBox":
        x, y, w, h = (float(v) for v in values)
        return cls(x, y, w, h)

    def pixels(self, width: int, height: int, margin: float = 0.25) -> tuple[int, int, int, int]:
        """(x0, y0, x1, y1) in pixel, con un po' di margine attorno (per le anteprime)."""
        mx, my = self.w * margin, self.h * margin
        x0, y0 = max(0.0, self.x - mx), max(0.0, self.y - my)
        x1, y1 = min(1.0, self.x + self.w + mx), min(1.0, self.y + self.h + my)
        return int(x0 * width), int(y0 * height), int(x1 * width), int(y1 * height)
