"""Le cartelle dove stanno già file simili a quello nuovo: per parole (nome, titolo, contenuto) e per
significato (embedding), raggruppate per cartella. Restano fuori la cartella di arrivo, le cartelle
di sistema e il Cestino."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any

from ..index import query_terms

FTS_LIMIT = 80
SEMANTIC_LIMIT = 60
SEMANTIC_FLOOR = 0.45
SAMPLES = 4
INBOXES = ("Downloads",)    # cartelle d'arrivo: non sono "il posto" di nessun file
CLOUD = "Library/Mobile Documents"
PACKAGES = (".app", ".abbu", ".photoslibrary", ".bundle", ".pkg", ".framework", ".lrdata", ".musiclibrary",
            ".fcpbundle", ".imovielibrary", ".xcodeproj")   # "file" del Mac fatti a cartella: dentro non si mette nulla


class NeighborFolders:
    def __init__(self, index: Any, home: Path | None = None) -> None:
        self.index = index
        self.home = home or Path.home()

    def find(self, doc: dict[str, Any], limit: int = 8,
             related: list[str] | None = None) -> list[tuple[Path, float, int, list[str]]]:
        """[(cartella, punteggio 0..1, quanti file simili, alcuni esempi)] dalla più adatta."""
        path = Path(doc["path"])
        scores: dict[Path, float] = defaultdict(float)
        similar: dict[Path, dict[str, None]] = defaultdict(dict)   # nomi in ordine, senza ripetizioni

        def add(hits: list[tuple[str, float]]) -> None:
            top = max((s for _p, s in hits), default=0.0) or 1.0
            for p, s in hits:
                found = Path(p)
                if found == path or not self._allowed(found.parent, path.parent):
                    continue
                scores[found.parent] += max(s, 0.0) / top
                similar[found.parent][found.name] = None

        words = " ".join(x for x in (path.stem.replace("_", " ").replace("-", " "), doc.get("title") or "",
                                     (doc.get("description") or "")[:200]) if x)
        terms = query_terms(words)
        if terms:
            need = 2 if len(terms) >= 3 else 1
            add([(p, s) for p, s, _snip in self.index.fts(words, None, FTS_LIMIT, min_match=need)])
        for other in [str(path), *(related or [])]:   # anche il significato degli altri lati (il fronte)
            vector = self.index.embedding(other)
            if vector:
                add(self.index.semantic(vector, None, SEMANTIC_LIMIT, min_score=SEMANTIC_FLOOR))
        if not scores:
            return []
        best = max(scores.values())
        ranked = sorted(scores, key=lambda f: -scores[f])[:limit]
        return [(f, round(scores[f] / best, 3), len(similar[f]), list(similar[f])[:SAMPLES])
                for f in ranked if f.is_dir()]

    def _allowed(self, folder: Path, arrival: Path) -> bool:
        if folder == arrival or any(folder == self.home / name for name in INBOXES):
            return False
        try:
            rel = folder.relative_to(self.home)
        except ValueError:
            return False                                  # fuori dalla home: dischi esterni, sistema
        text = rel.as_posix()
        if text.startswith(".") or "/." in text or any(Path(part).suffix.lower() in PACKAGES for part in rel.parts):
            return False
        return not (text.startswith("Library") and not text.startswith(CLOUD))
