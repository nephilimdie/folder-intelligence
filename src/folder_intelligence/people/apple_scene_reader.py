"""Scena, persone e animali con Apple Vision (Neural Engine, pochi centesimi di secondo a foto)."""

from __future__ import annotations

from pathlib import Path

from .face_box import FaceBox
from .photo_facts import PhotoFacts

MIN_LABEL_CONFIDENCE = 0.35
MAX_LABELS = 8


def _box(rect) -> FaceBox:
    """Da coordinate Vision (origine in basso a sinistra) a origine in alto a sinistra."""
    return FaceBox(float(rect.origin.x), 1.0 - float(rect.origin.y) - float(rect.size.height),
                   float(rect.size.width), float(rect.size.height))


class AppleSceneReader:
    """Restituisce i fatti della foto e i rettangoli degli animali (per riconoscerli dopo)."""

    def read(self, image: Path) -> tuple[PhotoFacts, list[tuple[str, FaceBox]]]:
        import objc
        import Vision
        from Foundation import NSURL

        with objc.autorelease_pool():
            handler = Vision.VNImageRequestHandler.alloc().initWithURL_options_(NSURL.fileURLWithPath_(str(image)),
                                                                                None)
            classify = Vision.VNClassifyImageRequest.alloc().init()
            humans = Vision.VNDetectHumanRectanglesRequest.alloc().init()
            animals = Vision.VNRecognizeAnimalsRequest.alloc().init()
            ok, _error = handler.performRequests_error_([classify, humans, animals], None)
            if not ok:
                return PhotoFacts(), []
            labels = [str(o.identifier()) for o in (classify.results() or [])
                      if float(o.confidence()) >= MIN_LABEL_CONFIDENCE][:MAX_LABELS]
            pets = []
            for o in animals.results() or []:
                names = o.labels() or []
                pets.append((str(names[0].identifier()).lower() if names else "animal", _box(o.boundingBox())))
            people = len(humans.results() or [])
        facts = PhotoFacts(people=people, animals=tuple(dict.fromkeys(p for p, _b in pets)), labels=tuple(labels))
        return facts, pets
