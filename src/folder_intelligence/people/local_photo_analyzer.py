"""Analisi delle foto sul Mac: scena e conteggi sempre; volti e animali solo se l'hai attivato."""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import replace
from pathlib import Path

from ..threads import run_blocking
from .model_store import model_path
from .photo_analyzer import PhotoAnalyzer
from .photo_reading import PhotoReading


class LocalPhotoAnalyzer(PhotoAnalyzer):
    def __init__(self, with_faces: bool) -> None:
        self.with_faces = with_faces
        self._faces = None       # OpenCvFaceReader, creato al primo uso (scarica i modelli)
        self._faces_failed = False

    async def available(self) -> bool:
        return sys.platform == "darwin" and importlib.util.find_spec("Vision") is not None

    async def analyze(self, image: Path) -> PhotoReading:
        try:
            return await run_blocking(self._analyze, image, timeout=60)
        except Exception:
            return PhotoReading()

    def _analyze(self, image: Path) -> PhotoReading:
        from .apple_scene_reader import AppleSceneReader
        from .pet_print_reader import PetPrintReader

        facts, pets = AppleSceneReader().read(image)
        if not self.with_faces:
            return PhotoReading(facts)
        reader = self._face_reader()
        faces = list(reader.read(image)) if reader else []
        faces += PetPrintReader().read(image, pets)
        humans = sum(1 for f in faces if not f.kind.is_pet)
        return PhotoReading(replace(facts, people=max(facts.people, humans), faces=humans), tuple(faces),
                            faces_checked=reader is not None)

    def _face_reader(self):
        if self._faces is None and not self._faces_failed:
            detector, recognizer = model_path("yunet"), model_path("sface")
            if detector and recognizer and importlib.util.find_spec("cv2"):
                from .opencv_face_reader import OpenCvFaceReader

                self._faces = OpenCvFaceReader(detector, recognizer)
            else:
                self._faces_failed = True
        return self._faces
