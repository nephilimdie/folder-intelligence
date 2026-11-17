"""Persone e animali nelle foto: scena, conteggi, volti riconosciuti e nomi (tutto locale e cifrato)."""

from .detected_face import DetectedFace
from .face_box import FaceBox
from .face_group import FaceGroup
from .face_repository import FaceRepository
from .local_photo_analyzer import LocalPhotoAnalyzer
from .people_service import PeopleService
from .person import Person
from .photo_analyzer import PhotoAnalyzer
from .photo_facts import PhotoFacts
from .photo_reading import PhotoReading
from .subject_kind import SubjectKind

__all__ = ["DetectedFace", "FaceBox", "FaceGroup", "FaceRepository", "LocalPhotoAnalyzer", "PeopleService",
           "Person", "PhotoAnalyzer", "PhotoFacts", "PhotoReading", "SubjectKind"]
