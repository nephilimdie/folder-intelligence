"""Persone nelle foto, dall'app: chi è stato riconosciuto, dargli un nome, le sue foto, il suo ritratto.
Il riconoscimento dei volti si accende solo quando lo chiedi; tutto resta su questo Mac."""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Any, Awaitable, Callable

from .job_view import JobView

Method = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]
GROUPS_TO_NAME = 24
PORTRAIT_SIDE = 160


class PeopleMethods:
    def __init__(self, server: Any) -> None:
        self.server = server

    def methods(self) -> dict[str, Method]:
        return {"people": self.people, "people_enable": self.enable, "people_name": self.name,
                "people_photos": self.photos, "people_forget": self.forget, "face": self.face,
                "people_analyze": self.analyze, "people_faces": self.faces, "people_portrait": self.portrait,
                "people_link": self.link, "people_remove": self.remove, "people_ignore": self.ignore,
                "people_restore": self.restore, "people_assign": self.assign}

    @property
    def service(self):
        return self.server.assistant.people

    async def people(self, _params: dict[str, Any]) -> dict[str, Any]:
        from ..threads import run_blocking

        svc = self.service
        pending = await run_blocking(svc.pending)
        hidden = svc.repository.ignored_groups()
        return {"enabled": svc.enabled, "pending": pending, "ignored": len(hidden),
                "ignored_groups": [{"id": g.id, "photos": g.photos, "kind": g.kind.value} for g in hidden],
                "people": [{"id": p.id, "name": p.name, "photos": p.photos, "kind": p.kind.value,
                            "contact": bool(p.contact)} for p in svc.people()],
                "groups": [{"id": g.id, "photos": g.photos, "kind": g.kind.value}
                           for g in svc.groups_to_name(GROUPS_TO_NAME)]}

    async def enable(self, params: dict[str, Any]) -> dict[str, Any]:
        """Acceso o spento dal pulsante dell'app; le foto si analizzano quando il Mac è libero."""
        self.service.enable(bool(params.get("on")))
        return await self.people({})

    async def analyze(self, _params: dict[str, Any]) -> dict[str, Any]:
        """"Analizza adesso": tutte le foto in attesa, subito, con avanzamento vero e Ferma.
        Mentre lavora, l'indicizzazione automatica si fa da parte (vede un lavoro attivo)."""
        from ..i18n import _

        ctx = self.server.assistant.fork()
        return {"job": self.server.start_job(_("app.people_analyze"), ctx, lambda: self._analyze(ctx),
                                             command="people").id}

    async def _analyze(self, ctx: Any):
        from ..commands.base import CommandResult
        from ..i18n import _
        from ..threads import run_blocking

        svc = self.service
        total = await run_blocking(svc.pending)
        done = 0
        ctx.status(_("app.background_people"))
        ctx.progress("people", 0, total)
        while total and not ctx.cancel.is_set():
            batch = await svc.analyze_pending(limit=40, cancel=ctx.cancel,
                                              progress=lambda n: ctx.progress("people", done + n, total))
            if not batch:
                break
            done += batch
        ctx.intelligence.index.flush(force=True)
        return CommandResult(_("app.people_analyzed", n=done), {"people_analyzed": done})

    async def name(self, params: dict[str, Any]) -> dict[str, Any]:
        named = self.service.name_group(int(params.get("group", -1)), str(params.get("name", "")).strip(),
                                        params.get("contact") or None)
        if named is None or not str(params.get("name", "")).strip():
            raise ValueError("unknown group or empty name")
        person, linked = named
        return {"person": {"id": person.id, "name": person.name}, "contact": linked}

    async def faces(self, params: dict[str, Any]) -> dict[str, Any]:
        """I volti più nitidi di una persona, per scegliere la foto di riferimento."""
        from ..threads import run_blocking

        found = self.service.repository.person_faces(int(params.get("person", -1)), 12)
        crops = [await run_blocking(self._portrait, (path, box)) for _face, path, box in found]
        return {"faces": [{"face": face, "jpeg": jpeg} for (face, _p, _b), jpeg in zip(found, crops) if jpeg]}

    async def portrait(self, params: dict[str, Any]) -> dict[str, Any]:
        ok = self.service.repository.set_portrait(int(params.get("person", -1)), int(params.get("face", -1)))
        if not ok:
            raise ValueError("not a face of this person")
        return {"ok": True}

    async def assign(self, params: dict[str, Any]) -> dict[str, Any]:
        """Il volto in questa foto è di un'altra persona: una con nome ("to") o una nuova ("name", "contact")."""
        from ..people import name_cache

        repo = self.service.repository
        if params.get("to") is not None:
            target = int(params["to"])
        else:
            name = str(params.get("name") or "").strip()
            if not name:
                raise ValueError("who is it?")
            target = repo.person_named(name, contact=params.get("contact") or None).id
            name_cache.remember([name])
        source = {"person": int(params["person"])} if params.get("person") is not None \
            else {"group": int(params.get("group", -1))}
        moved = repo.assign(str(params.get("path", "")), target, **source)
        return {"moved": moved, "person": target}

    async def ignore(self, params: dict[str, Any]) -> dict[str, Any]:
        """Togli questo volto: sbagliato o non riconoscibile; non torna nemmeno con le foto nuove."""
        self.service.repository.ignore_group(int(params.get("group", -1)))
        return await self.people({})

    async def restore(self, params: dict[str, Any]) -> dict[str, Any]:
        group = params.get("group")
        self.service.repository.restore_ignored(int(group) if group is not None else None)
        return await self.people({})

    async def remove(self, params: dict[str, Any]) -> dict[str, Any]:
        """L'algoritmo ha sbagliato: in questa foto non c'è questa persona."""
        repo, path = self.service.repository, str(params.get("path", ""))
        removed = repo.remove_from_person(int(params["person"]), path) if params.get("person") is not None \
            else repo.remove_from_group(int(params.get("group", -1)), path)
        return {"removed": removed}

    async def link(self, params: dict[str, Any]) -> dict[str, Any]:
        """Collega la persona al contatto scelto nell'app (o lo scollega con contact vuoto)."""
        from ..people import name_cache

        name = str(params.get("name") or "").strip() or None
        self.service.repository.link_contact(int(params.get("person", -1)), params.get("contact") or None, name)
        if name:
            name_cache.remember([name])
        return await self.people({})

    async def photos(self, params: dict[str, Any]) -> dict[str, Any]:
        from ..results import ResultSet

        repo = self.service.repository
        if params.get("person") is not None:
            paths = repo.photos_of(person_ids=[int(params["person"])])
        else:
            paths = repo.photos_of(group=int(params.get("group", -1)))
        found = ResultSet.from_paths("", paths, self.server.assistant.intelligence.index, "faces", limit=None)
        boxes = repo.boxes(person=int(params["person"])) if params.get("person") is not None \
            else repo.boxes(group=int(params.get("group", -1)))
        return {"items": [{**JobView.hit(h), "faces": boxes.get(h.path, [])} for h in found.hits]}

    async def forget(self, _params: dict[str, Any]) -> dict[str, Any]:
        """Cancella volti e nomi (l'app chiede prima conferma) e spegne il riconoscimento."""
        removed = self.service.forget_all()
        self.service.enable(False)
        return {"removed": removed}

    async def face(self, params: dict[str, Any]) -> dict[str, Any]:
        """Il ritratto di un gruppo o di una persona: JPEG piccolo in memoria, mai salvato su disco."""
        from ..threads import run_blocking

        repo = self.service.repository
        samples = repo.person_samples(int(params["person"])) if params.get("person") is not None \
            else repo.samples(int(params.get("group", -1)), 1)
        data = await run_blocking(self._portrait, samples[0]) if samples else None
        return {"jpeg": data}

    @staticmethod
    def _portrait(sample: tuple[str, list[float]]) -> str | None:
        import cv2

        from ..people.face_box import FaceBox
        from ..photo_search.signature_reader import SignatureReader

        path, box = sample
        img = SignatureReader().load(Path(path), 1600)
        if img is None:
            return None
        x0, y0, x1, y1 = FaceBox.from_list(box).pixels(img.shape[1], img.shape[0])
        face = img[y0:y1, x0:x1]
        if face.size == 0:
            return None
        side = max(face.shape[:2])
        if side > PORTRAIT_SIDE:
            face = cv2.resize(face, (round(face.shape[1] * PORTRAIT_SIDE / side), round(face.shape[0] * PORTRAIT_SIDE / side)),
                              interpolation=cv2.INTER_AREA)
        ok, buf = cv2.imencode(".jpg", face, [cv2.IMWRITE_JPEG_QUALITY, 85])
        return base64.b64encode(buf.tobytes()).decode() if ok else None
