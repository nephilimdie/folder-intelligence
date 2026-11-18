"""Elenco delle cartelle che l'app conosce, per completare e capire i nomi scritti ("cartella Private").

Fonti: cartelle sorvegliate, cartelle standard della home, sottocartelle della cartella di lavoro,
cartelle con file indicizzati (e le loro sottocartelle dirette). Ricerca per prefisso con un Trie,
errori di battitura con la distanza di Levenshtein, ordine per peso (fonte + file indicizzati).
"""

from __future__ import annotations

import os
import time
import unicodedata
from collections import Counter
from pathlib import Path
from typing import TYPE_CHECKING

from .edit_distance import allowed_typos, levenshtein
from .folder_source import FolderSource
from .known_folder import KnownFolder
from .prefix_trie import PrefixTrie

if TYPE_CHECKING:
    from ..index import Index

STANDARD = ("Desktop", "Documents", "Downloads", "Pictures", "Music", "Movies",
            "Library/Mobile Documents/com~apple~CloudDocs")
REFRESH_SECONDS = 60
MAX_CHILDREN = 200


def normalize(name: str) -> str:
    text = unicodedata.normalize("NFKD", name.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


class FolderDirectory:
    def __init__(self, index: "Index | None" = None, home: Path | None = None) -> None:
        self.index = index
        self.home = home or Path.home()
        self._folders: dict[Path, KnownFolder] = {}
        self._trie = PrefixTrie()
        self._built: tuple[float, Path | None] = (0.0, None)
        self._home_scan: list[Path] = []

    # ------------------------------------------------------------ costruzione
    def refresh(self, working: Path | None = None) -> None:
        if time.monotonic() - self._built[0] < REFRESH_SECONDS and self._built[1] == working:
            return
        folders: dict[Path, KnownFolder] = {}

        def add(path: Path, source: FolderSource, files: int = 0) -> None:
            old = folders.get(path)
            if old is None or source.weight + files > old.weight:
                folders[path] = KnownFolder(path, source, files)

        for rel in STANDARD:
            if (self.home / rel).is_dir():
                add(self.home / rel, FolderSource.STANDARD)
                for child in self._children(self.home / rel):   # Documenti/Private, Immagini/foto…
                    add(child, FolderSource.NESTED)
        for watched in self._watched():
            add(watched, FolderSource.WATCHED)
            for child in self._children(watched):
                add(child, FolderSource.NESTED)
        if working is not None:
            for child in self._children(working):
                add(child, FolderSource.WORKING)
        for path in self._home_scan:
            add(path, FolderSource.HOME)
        for path, files in self._indexed().items():
            add(path, FolderSource.INDEXED, files)
        self._folders = folders
        self._trie = PrefixTrie()
        for folder in folders.values():
            self._trie.insert(normalize(folder.name), folder)
        self._built = (time.monotonic(), working)

    def use_home_scan(self, paths: list[Path]) -> None:
        """Cartelle trovate scansionando la home: entrano nei suggerimenti (con il peso più basso)."""
        self._home_scan = list(paths)
        self._built = (0.0, None)

    def _watched(self) -> list[Path]:
        try:
            from .. import settings

            return [Path(f) for f in settings.load().watched_folders if Path(f).is_dir()]
        except Exception:
            return []

    @staticmethod
    def _children(folder: Path) -> list[Path]:
        try:
            with os.scandir(folder) as entries:
                return [Path(e.path) for e in entries if e.is_dir(follow_symlinks=False)
                        and not e.name.startswith(".")][:MAX_CHILDREN]
        except OSError:
            return []

    def _indexed(self) -> Counter:
        """Cartelle che contengono file indicizzati, con quanti file (frequenza d'uso)."""
        counts: Counter = Counter()
        if self.index is None:
            return counts
        try:
            with self.index.conn() as c:
                for row in c.execute("SELECT path FROM docs"):
                    counts[Path(row["path"]).parent] += 1
        except Exception:
            return Counter()
        return counts

    # ------------------------------------------------------------ ricerca
    def starting_with(self, prefix: str, working: Path | None = None, limit: int = 20) -> list[KnownFolder]:
        self.refresh(working)
        found = self._trie.starting_with(normalize(prefix))
        return sorted(found, key=lambda f: (-f.weight, len(f.name)))[:limit]

    def similar(self, word: str, working: Path | None = None, limit: int = 10) -> list[KnownFolder]:
        """Cartelle con un nome quasi uguale (errori di battitura)."""
        self.refresh(working)
        target, typos = normalize(word), allowed_typos(word)
        if not typos:
            return []
        scored = [(levenshtein(target, normalize(f.name), typos), f) for f in self._folders.values()]
        return [f for d, f in sorted((s for s in scored if s[0] <= typos), key=lambda s: (s[0], -s[1].weight))][:limit]

    def suggest(self, word: str, working: Path | None = None, limit: int = 20) -> list[KnownFolder]:
        return self.starting_with(word, working, limit) or self.similar(word, working, limit)

    def resolve(self, name: str, working: Path | None = None) -> Path | None:
        """La cartella che si intende con un nome scritto: uguale (la più importante) o con un errore di battitura."""
        self.refresh(working)
        target = normalize(name.strip().strip("/"))
        exact = [f for f in self._folders.values() if normalize(f.name) == target]
        if exact:
            return max(exact, key=lambda f: f.weight).path
        close = self.similar(name, working, limit=2)
        return close[0].path if len(close) == 1 or (close and len(name) > 6) else None
