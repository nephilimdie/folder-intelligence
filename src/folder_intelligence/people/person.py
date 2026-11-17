"""Una persona (o un animale) a cui hai dato un nome (DTO)."""

from __future__ import annotations

from dataclasses import dataclass

from .subject_kind import SubjectKind


@dataclass(frozen=True)
class Person:
    id: int
    name: str
    kind: SubjectKind = SubjectKind.PERSON
    contact: str | None = None     # identificativo del contatto del Mac, se collegato
    photos: int = 0
