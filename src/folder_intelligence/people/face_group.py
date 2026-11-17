"""Un gruppo di volti che sembrano della stessa persona (o dello stesso animale) (DTO)."""

from __future__ import annotations

from dataclasses import dataclass

from .subject_kind import SubjectKind


@dataclass(frozen=True)
class FaceGroup:
    id: int
    kind: SubjectKind
    photos: int
    person: str | None = None      # nome, se l'hai già detto
