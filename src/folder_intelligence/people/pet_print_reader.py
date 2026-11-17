"""Impronta di un animale (cane o gatto) con Apple Vision: riconosce lo stesso animale in più foto.

Sperimentale: funziona bene con animali dall'aspetto diverso, meno con due gatti uguali.
"""

from __future__ import annotations

from pathlib import Path

from .detected_face import DetectedFace
from .face_box import FaceBox
from .subject_kind import SubjectKind


class PetPrintReader:
    def read(self, image: Path, pets: list[tuple[str, FaceBox]]) -> list[DetectedFace]:
        import numpy as np
        import objc
        import Quartz
        import Vision
        from Foundation import NSURL

        out = []
        with objc.autorelease_pool():
            url = NSURL.fileURLWithPath_(str(image))
            for name, box in pets:
                request = Vision.VNGenerateImageFeaturePrintRequest.alloc().init()
                # Vision vuole l'origine in basso a sinistra
                request.setRegionOfInterest_(Quartz.CGRectMake(box.x, 1.0 - box.y - box.h, box.w, box.h))
                handler = Vision.VNImageRequestHandler.alloc().initWithURL_options_(url, None)
                ok, _error = handler.performRequests_error_([request], None)
                results = request.results() if ok else None
                if not results:
                    continue
                vector = np.frombuffer(bytes(results[0].data()), dtype=np.float32)
                vector = vector / (np.linalg.norm(vector) or 1.0)
                out.append(DetectedFace(SubjectKind.parse(name), box, tuple(float(v) for v in vector)))
        return out
