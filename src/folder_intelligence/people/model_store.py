"""Modelli per i volti (OpenCV Zoo: YuNet MIT, SFace Apache-2.0), scaricati al primo uso.

Si salvano in ~/.folder_intelligence/models e si usano solo se l'impronta SHA-256 corrisponde.
"""

from __future__ import annotations

import hashlib
import urllib.request
from pathlib import Path

ZOO = "https://github.com/opencv/opencv_zoo/raw/main/models"
MODELS = {
    "yunet": (f"{ZOO}/face_detection_yunet/face_detection_yunet_2023mar.onnx",
              "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"),
    "sface": (f"{ZOO}/face_recognition_sface/face_recognition_sface_2021dec.onnx",
              "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79"),
}


def models_dir() -> Path:
    from ..audit import app_home

    return app_home() / "models"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def model_path(name: str, download: bool = True) -> Path | None:
    """Percorso del modello verificato; lo scarica se manca. None se non disponibile."""
    url, digest = MODELS[name]
    path = models_dir() / Path(url).name
    if path.exists() and _sha256(path) == digest:
        return path
    if not download:
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "folder-intelligence"})
        with urllib.request.urlopen(request, timeout=120) as response, open(tmp, "wb") as out:
            while chunk := response.read(1 << 20):
                out.write(chunk)
        if _sha256(tmp) != digest:
            tmp.unlink(missing_ok=True)
            return None
        tmp.replace(path)
        return path
    except OSError:
        tmp.unlink(missing_ok=True)
        return None
