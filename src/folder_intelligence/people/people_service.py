"""Servizio di dominio "persone nelle foto": quello che i comandi della chat possono chiedere."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from . import name_cache
from .contacts_directory import ContactsDirectory
from .face_clusterer import FaceClusterer
from .face_group import FaceGroup
from .face_repository import FaceRepository
from .local_photo_analyzer import LocalPhotoAnalyzer
from .person import Person
from .photo_analyzer import PhotoAnalyzer

if TYPE_CHECKING:
    from ..index import Index

MIN_GROUP_PHOTOS = 3     # gruppi più piccoli non vale la pena chiederli


class PeopleService:
    def __init__(self, index: "Index", analyzer: PhotoAnalyzer | None = None,
                 contacts: ContactsDirectory | None = None) -> None:
        from .. import settings

        self.repository = FaceRepository(index)
        self.analyzer = analyzer or LocalPhotoAnalyzer(with_faces=settings.load().faces_enabled)
        self.contacts = contacts or ContactsDirectory()
        name_cache.remember([p.name for p in self.repository.people()])

    # ------------------------------------------------------------ attivazione
    @property
    def enabled(self) -> bool:
        return bool(getattr(self.analyzer, "with_faces", False))

    def enable(self, on: bool) -> None:
        from .. import settings

        settings.update(faces_enabled=on)
        if hasattr(self.analyzer, "with_faces"):
            self.analyzer.with_faces = on

    # ------------------------------------------------------------ lavoro in background
    async def analyze_pending(self, limit: int = 40, cancel: threading.Event | None = None,
                              progress: Callable[[int], None] | None = None) -> int:
        """Analizza le foto già indicizzate che non hanno ancora scena e volti, poi raggruppa."""
        if not await self.analyzer.available():
            return 0
        done = 0
        for path in self.repository.photos_to_analyze(limit, self.enabled):
            if cancel is not None and cancel.is_set():
                break
            if Path(path).exists():
                reading = await self.analyzer.analyze(Path(path))
                self.repository.save_photo(path, reading.facts, reading.faces, reading.faces_checked)
                done += 1
                if progress:
                    progress(done)
        if done:
            FaceClusterer(self.repository).run()
        return done

    def pending(self) -> int:
        return len(self.repository.photos_to_analyze(100_000, self.enabled))

    # ------------------------------------------------------------ nomi
    def groups_to_name(self, limit: int = 8) -> list[FaceGroup]:
        return [g for g in self.repository.groups(unnamed_only=True, limit=limit) if g.photos >= MIN_GROUP_PHOTOS]

    def name_group(self, group_id: int, name: str, contact_id: str | None = None) -> tuple[Person, bool] | None:
        """Dà un nome al gruppo; per le persone cerca il contatto del Mac (o usa quello scelto nell'app).
        (persona, collegata ai Contatti)"""
        group = self.repository.group(group_id)
        if group is None:
            return None
        if contact_id:   # scelto nell'app, che ha il permesso dei Contatti
            contact = (name.strip(), contact_id)
        else:
            contact = None if group.kind.is_pet else self.contacts.match(name)
        person = self.repository.name_group(group_id, contact[0] if contact else name.strip(), group.kind,
                                            contact[1] if contact else None)
        name_cache.remember([person.name, name])
        return person, contact is not None

    def people(self) -> list[Person]:
        return self.repository.people()

    def find_people(self, names: list[str]) -> tuple[list[Person], list[str]]:
        """(persone trovate, nomi sconosciuti). Va bene anche solo il nome o un soprannome nei Contatti."""
        known = self.people()
        found, missing = [], []
        for name in names:
            low = name.strip().lower()
            match = next((p for p in known if p.name.lower() == low), None) or \
                next((p for p in known if low in p.name.lower().split()), None)
            (found.append(match) if match else missing.append(name))
        return found, missing

    def forget_all(self) -> int:
        name_cache.forget()
        return self.repository.forget_all()
