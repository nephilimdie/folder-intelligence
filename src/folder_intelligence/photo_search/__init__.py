"""Ricerca per foto: stessa foto, copie, ritagli (firme visive + OpenCV) e foto con lo stesso contenuto."""

from .match_kind import MatchKind
from .photo_finder import PhotoFinder
from .photo_match import PhotoMatch

__all__ = ["MatchKind", "PhotoFinder", "PhotoMatch"]
