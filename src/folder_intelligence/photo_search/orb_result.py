"""Esito della verifica geometrica con OpenCV ORB + RANSAC (DTO)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class OrbResult:
    good_matches: int = 0
    inliers: int = 0
    normalized_matches: float = 0.0
    absolute_strength: float = 0.0
    inlier_ratio: float = 0.0
    geometric_score: float = 0.0
    homography: bool = False
