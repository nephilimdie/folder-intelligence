"""Quando due immagini sono davvero la stessa: soglie e modello dell'estensione image-finder
(`match-policy.js`), tarati su confronti reali."""

from __future__ import annotations

import math

from .fast_comparison import FastComparison
from .match_kind import MatchKind
from .orb_result import OrbResult

LOGISTIC = {"intercept": -5.45, "hash": 1.15, "color": 0.65, "aspect": 0.20, "fast": 0.65, "normalized": 1.35,
            "strength": 1.10, "inlier_ratio": 2.55, "geometric": 2.65, "homography": 0.75}


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


class MatchPolicy:
    @staticmethod
    def should_try_orb(f: FastComparison) -> bool:
        if f.aspect_similarity < 0.45:
            return False
        if f.partial:
            return f.fast_score >= 0.58 and f.color_similarity >= 0.55
        return f.fast_score >= 0.62 or (f.hash_similarity >= 0.64 and f.color_similarity >= 0.60)

    @staticmethod
    def decide(f: FastComparison, orb: OrbResult | None = None) -> tuple[MatchKind, float] | None:
        """(perché corrispondono, punteggio 0.65–0.99) oppure None se non sono la stessa immagine."""
        orb = orb or OrbResult()
        visual = (f.hash_similarity >= 0.78 and f.color_similarity >= 0.92 and f.aspect_similarity >= 0.76
                  and f.fast_score >= 0.87) if f.partial else \
            (f.hash_similarity >= 0.72 and f.color_similarity >= 0.90 and f.aspect_similarity >= 0.72
             and f.fast_score >= 0.82)
        # più severo dell'estensione (inlier ≥ 15, ≥ 50%): in un archivio di migliaia di foto le coincidenze
        # casuali sono molte di più che tra le immagini di una pagina web
        geometric = (orb.homography and orb.good_matches >= 15 and orb.inliers >= 15 and orb.normalized_matches >= 0.16
                     and orb.inlier_ratio >= 0.50 and orb.geometric_score >= 0.55)
        visual = visual and f.informative   # due fogli bianchi "si somigliano" sempre: serve la geometria
        if visual and not geometric:
            score = _clamp(0.65 + (f.fast_score - 0.82) * 1.5 + (f.color_similarity - 0.90) * 0.8
                           + (f.hash_similarity - 0.72) * 0.3, 0.65, 0.96)
            return (MatchKind.CROP if f.partial else MatchKind.SAME), score
        if not geometric:
            return None
        z = LOGISTIC["intercept"] + sum(LOGISTIC[k] * v for k, v in (
            ("hash", f.hash_similarity), ("color", f.color_similarity), ("aspect", f.aspect_similarity),
            ("fast", f.fast_score), ("normalized", orb.normalized_matches), ("strength", orb.absolute_strength),
            ("inlier_ratio", orb.inlier_ratio), ("geometric", orb.geometric_score), ("homography", 1.0)))
        logistic = 1 / (1 + math.exp(-z))
        return MatchKind.GEOMETRIC, _clamp(max(logistic, orb.geometric_score * 0.78 + f.fast_score * 0.22), 0.65, 0.99)
