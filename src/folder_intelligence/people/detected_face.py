"""Un volto (o un muso) trovato in una foto, con la sua "impronta" numerica (DTO)."""

from __future__ import annotations

from dataclasses import dataclass, field

from .face_box import FaceBox
from .subject_kind import SubjectKind


@dataclass(frozen=True)
class DetectedFace:
    kind: SubjectKind
    box: FaceBox
    embedding: tuple[float, ...] = field(default_factory=tuple)   # vuota se non calcolabile
    score: float = 0.0
