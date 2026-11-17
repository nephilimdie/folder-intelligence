"""Anteprima di un gruppo: ritaglia alcuni volti e li apre in Quick Look, per dirti chi è."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from .face_box import FaceBox


def crop_faces(samples: list[tuple[str, list[float]]]) -> list[Path]:
    """Ritagli JPEG dei volti in una cartella temporanea privata (cancellati al riavvio)."""
    import cv2

    folder = Path(tempfile.mkdtemp(prefix="fi-faces-"))
    out = []
    for i, (path, box) in enumerate(samples):
        img = cv2.imread(path)
        if img is None:
            continue
        x0, y0, x1, y1 = FaceBox.from_list(box).pixels(img.shape[1], img.shape[0])
        target = folder / f"volto-{i + 1}.jpg"
        if x1 > x0 and y1 > y0 and cv2.imwrite(str(target), img[y0:y1, x0:x1]):
            out.append(target)
    return out


def show(images: list[Path]) -> None:
    if images:
        subprocess.Popen(["qlmanage", "-p", *map(str, images)], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
