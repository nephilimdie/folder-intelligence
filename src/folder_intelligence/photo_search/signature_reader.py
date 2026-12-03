"""Legge un'immagine (anche HEIC/GIF, convertiti con `sips`) e ne calcola la firma visiva."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from .image_signature import COLOR_GRID, ImageSignature

DIRECT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}   # OpenCV li legge da sé
WORK_SIDE = 640          # lato massimo dell'immagine di lavoro (ritagli, ORB)
BIG_FILE = 1_500_000     # oltre: decodifica JPEG ridotta a 1/4 (molto più veloce)


class SignatureReader:
    def load(self, path: Path, side: int = WORK_SIDE):
        """Immagine BGR ridotta a `side` (WORK_SIDE di solito), oppure None se non leggibile."""
        import cv2

        source = path if path.suffix.lower() in DIRECT else self._convert(path)
        if source is None:
            return None
        try:
            flag = cv2.IMREAD_REDUCED_COLOR_4 if source.stat().st_size > BIG_FILE else cv2.IMREAD_COLOR
            img = cv2.imread(str(source), flag)
        finally:
            if source != path:
                source.unlink(missing_ok=True)
        if img is None or img.size == 0:
            return None
        scale = side / max(img.shape[:2])
        if scale < 1:
            img = cv2.resize(img, (max(1, round(img.shape[1] * scale)), max(1, round(img.shape[0] * scale))),
                             interpolation=cv2.INTER_AREA)
        return img

    @staticmethod
    def signature(img) -> ImageSignature:
        import cv2

        h, w = img.shape[:2]
        gray = cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (9, 8), interpolation=cv2.INTER_AREA)
        bits = (gray[:, :8] > gray[:, 1:]).flatten()
        dhash = sum(1 << i for i, b in enumerate(bits) if b)
        grid = cv2.resize(img, (COLOR_GRID, COLOR_GRID), interpolation=cv2.INTER_AREA)
        colors = cv2.cvtColor(grid, cv2.COLOR_BGR2RGB).tobytes()
        return ImageSignature(dhash, colors, w / h if h else 1.0)

    def read(self, path: Path) -> ImageSignature | None:
        img = self.load(path)
        return self.signature(img) if img is not None else None

    @staticmethod
    def _convert(path: Path) -> Path | None:
        out = Path(tempfile.mkstemp(suffix=".jpg", prefix="fi-sig-")[1])
        try:
            r = subprocess.run(["sips", "-s", "format", "jpeg", "-Z", "1200", str(path), "--out", str(out)],
                               capture_output=True, timeout=60)
        except (OSError, subprocess.SubprocessError):
            r = None
        if r is None or r.returncode != 0 or not out.exists() or out.stat().st_size == 0:
            out.unlink(missing_ok=True)
            return None
        return out
