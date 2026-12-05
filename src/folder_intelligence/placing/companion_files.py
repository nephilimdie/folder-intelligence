"""File che vanno insieme: fronte e retro di un documento, pagina 1 e 2, front/back. Stanno nella
stessa cartella e hanno lo stesso nome a parte la parola del lato: vanno messi nello stesso posto,
e il lato con più testo (il fronte) aiuta a capire quello con poco (il retro)."""

from __future__ import annotations

import re
from pathlib import Path

from .. import vocab


class CompanionFiles:
    @staticmethod
    def key(name: str) -> str:
        """Il nome senza la parola del lato né i numeri di pagina: "CI_Stefano_fronte.jpeg" → "ci stefano"."""
        sides = "|".join(re.escape(w) for w in vocab.words("place.sides"))
        stem = Path(name).stem.lower()
        stem = re.sub(rf"(?<![a-z])({sides})(?![a-z])", " ", stem)
        stem = re.sub(r"[_\-\s.()]+", " ", stem)
        stem = re.sub(r"(?<![a-z0-9])(?:p(?:ag)?\.?\s?)?\d{1,2}(?![0-9])", " ", stem)   # "p1", "pag 2", "2"
        return " ".join(stem.split())

    WINDOW = 1800   # arrivati entro mezz'ora: lo stesso documento scansionato o fotografato insieme

    @staticmethod
    def nearby(path: Path) -> list[Path]:
        """I file arrivati nella stessa cartella più o meno insieme: tra questi l'AI riconosce gli altri lati."""
        try:
            when = path.stat().st_mtime
            siblings = [p for p in path.parent.iterdir() if p.is_file() and p != path and not p.name.startswith(".")]
            return sorted((p for p in siblings if abs(p.stat().st_mtime - when) <= CompanionFiles.WINDOW),
                          key=lambda p: abs(p.stat().st_mtime - when))[:4]
        except OSError:
            return []

    @staticmethod
    def of(path: Path) -> list[Path]:
        """Gli altri lati dello stesso documento, accanto al file (al più tre)."""
        key = CompanionFiles.key(path.name)
        if len(key) < 3 or key == path.stem.lower():
            return []
        try:
            siblings = [p for p in path.parent.iterdir() if p.is_file() and p != path and not p.name.startswith(".")]
        except OSError:
            return []
        return sorted(p for p in siblings if CompanionFiles.key(p.name) == key)[:3]
