"""Confronto rapido tra due firme (DTO): somiglianza di forma, colori e proporzioni."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FastComparison:
    hash_similarity: float
    color_similarity: float
    aspect_similarity: float
    fast_score: float          # 0.52 forma + 0.38 colori + 0.10 proporzioni
    partial: bool = False      # confronto su un ritaglio (una delle due è un ritaglio dell'altra)
    informative: bool = True   # entrambe hanno abbastanza contrasto perché forma e colori dicano qualcosa
