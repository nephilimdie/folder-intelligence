"""Come riordinare una cartella (strategia scelta nell'app o nella chat)."""

from __future__ import annotations

from enum import Enum


class OrganizeMethod(str, Enum):
    TYPE = "type"              # Documenti, Immagini, Musica… (le cartelle di categoria)
    YEAR = "year"              # 2023, 2024…
    YEAR_MONTH = "year_month"  # 2024/03 Marzo
