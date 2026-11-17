"""Volti umani con OpenCV: YuNet li trova, SFace calcola l'impronta per riconoscere la stessa persona."""

from __future__ import annotations

import threading
from pathlib import Path

from .detected_face import DetectedFace
from .face_box import FaceBox
from .subject_kind import SubjectKind

MIN_SCORE = 0.85
MIN_FACE_PIXELS = 48     # volti più piccoli (folla, sfondo) non si riconoscono bene


class OpenCvFaceReader:
    def __init__(self, detector_model: Path, recognizer_model: Path) -> None:
        import cv2

        self._detector = cv2.FaceDetectorYN.create(str(detector_model), "", (320, 320), MIN_SCORE, 0.3, 5000)
        self._recognizer = cv2.FaceRecognizerSF.create(str(recognizer_model), "")
        self._lock = threading.Lock()   # gli oggetti OpenCV non sono thread-safe

    def read(self, image: Path) -> list[DetectedFace]:
        import cv2
        import numpy as np

        img = cv2.imread(str(image))
        if img is None:
            return []
        height, width = img.shape[:2]
        out = []
        with self._lock:
            self._detector.setInputSize((width, height))
            _ok, faces = self._detector.detect(img)
            for face in faces if faces is not None else []:
                if face[2] < MIN_FACE_PIXELS or face[3] < MIN_FACE_PIXELS:
                    continue
                vector = self._recognizer.feature(self._recognizer.alignCrop(img, face)).flatten()
                vector = vector / (np.linalg.norm(vector) or 1.0)
                box = FaceBox(face[0] / width, face[1] / height, face[2] / width, face[3] / height)
                out.append(DetectedFace(SubjectKind.PERSON, box, tuple(float(v) for v in vector), float(face[-1])))
        return out
