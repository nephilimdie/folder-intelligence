"""Un'immagine trovata cercando per foto (DTO)."""

from __future__ import annotations

from dataclasses import dataclass

from .match_kind import MatchKind


@dataclass(frozen=True)
class PhotoMatch:
    path: str
    score: float
    kind: MatchKind
