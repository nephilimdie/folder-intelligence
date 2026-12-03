"""Verifica geometrica: punti caratteristici ORB, ratio test di Lowe e omografia con RANSAC.

Conferma che due immagini mostrano la stessa cosa anche se una è ritagliata, ruotata, ridimensionata o
fotografata da uno schermo (come `opencv-core.js` dell'estensione image-finder)."""

from __future__ import annotations

import math

from .orb_result import OrbResult

FEATURES = 1000
RATIO = 0.75
RANSAC_PX = 5.0
MIN_AREA = 0.04   # la foto trovata dentro l'altra occupa almeno il 4% dell'immagine


class OrbMatcher:
    def __init__(self, reference_img) -> None:
        import cv2

        self._cv2 = cv2
        self._orb = cv2.ORB_create(FEATURES)
        self._matcher = cv2.BFMatcher(cv2.NORM_HAMMING)
        self._ref_kp, self._ref_des = self._orb.detectAndCompute(cv2.cvtColor(reference_img, cv2.COLOR_BGR2GRAY), None)
        self._ref_shape = reference_img.shape[:2]

    def match(self, candidate_img) -> OrbResult:
        cv2 = self._cv2
        kp, des = self._orb.detectAndCompute(cv2.cvtColor(candidate_img, cv2.COLOR_BGR2GRAY), None)
        if self._ref_des is None or des is None or len(kp) < 2 or len(self._ref_kp) < 2:
            return OrbResult()
        good = [m for m, n in (p for p in self._matcher.knnMatch(self._ref_des, des, k=2) if len(p) == 2)
                if m.distance < RATIO * n.distance]
        normalized = min(1.0, len(good) / max(12, min(len(kp), 60)))
        strength = 1 - math.exp(-len(good) / 18)
        if len(good) < 4:
            return OrbResult(len(good), 0, normalized, strength, 0.0, min(normalized * 0.45, 0.45), False)
        import numpy as np

        src = np.float32([self._ref_kp[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
        dst = np.float32([kp[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
        homography, mask = cv2.findHomography(src, dst, cv2.RANSAC, RANSAC_PX)
        if mask is None or not self._plausible(homography, candidate_img.shape):
            return OrbResult(len(good), 0, normalized, strength, 0.0, min(normalized * 0.45, 0.45), False)
        inliers = int(mask.sum())
        ratio = inliers / len(good)
        geometric = max(0.0, min(1.0, ratio * 0.72 + strength * 0.28))
        return OrbResult(len(good), inliers, normalized, strength, ratio, geometric, True)

    def _plausible(self, homography, candidate_shape) -> bool:
        """Una trasformazione vera porta la foto in un quadrilatero convesso, non piegato né schiacciato:
        su immagini povere di dettagli (fogli, cielo) RANSAC trova a volte trasformazioni assurde."""
        import numpy as np

        if homography is None:
            return False
        det = float(np.linalg.det(homography[:2, :2]))
        if not 0.05 < det < 20:
            return False
        h, w = self._ref_shape
        corners = np.float32([[0, 0], [w, 0], [w, h], [0, h]]).reshape(-1, 1, 2)
        quad = self._cv2.perspectiveTransform(corners, homography)
        if not self._cv2.isContourConvex(quad.astype(np.float32)):
            return False
        area = abs(self._cv2.contourArea(quad))
        return area >= MIN_AREA * candidate_shape[0] * candidate_shape[1]
