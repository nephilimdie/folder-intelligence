"""Risultato dell'analisi di una foto: fatti della scena e volti trovati (DTO)."""

from __future__ import annotations

from dataclasses import dataclass, field

from .detected_face import DetectedFace
from .photo_facts import PhotoFacts


@dataclass(frozen=True)
class PhotoReading:
    facts: PhotoFacts = PhotoFacts()
    faces: tuple[DetectedFace, ...] = field(default_factory=tuple)
    faces_checked: bool = False      # True se i volti sono stati cercati (riconoscimento attivo)
