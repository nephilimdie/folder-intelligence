"""Etichette della classificazione di Apple (in inglese) tradotte con il vocabolario (`scene.labels`)."""

from __future__ import annotations

from .. import vocab


def translations(label: str) -> list[str]:
    """La parola della scena in ogni lingua, compresa l'etichetta originale ("beach" → spiaggia, beach)."""
    from ..i18n import SUPPORTED

    label = label.lower()
    words = [(vocab.in_language("scene.labels", code) or {}).get(label) for code in SUPPORTED]
    return list(dict.fromkeys([*(w for w in words if w), label.replace("_", " ")]))
