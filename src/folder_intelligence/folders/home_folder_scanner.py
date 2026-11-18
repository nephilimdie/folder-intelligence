"""Scansione delle cartelle della home (solo i nomi, mai i file) per aiutare il completamento.

Salta cartelle nascoste, ~/Library, pacchetti (.app, librerie di Foto) e cartelle di codice; si ferma
dopo MAX_SECONDS o MAX_FOLDERS. L'elenco resta in memoria (non si salva su disco).
"""

from __future__ import annotations

import os
import time
from pathlib import Path

MAX_SECONDS = 5.0
MAX_FOLDERS = 20_000
SKIP_NAMES = {"Library", "Applications", "node_modules", "__pycache__", "site-packages", "venv", ".venv", "env",
              "build", "dist", "DerivedData", "Pods", "vendor", "target"}
SKIP_SUFFIXES = (".app", ".photoslibrary", ".bundle", ".framework", ".pkg", ".plugin", ".xcodeproj", ".abbu",
                 ".photolibrary", ".musiclibrary", ".tvlibrary", ".fcpbundle", ".imovielibrary")


class HomeFolderScanner:
    def __init__(self, home: Path | None = None, depth: int = 4) -> None:
        self.home = home or Path.home()
        self.depth = depth

    def scan(self) -> list[Path]:
        """Cartelle fino a `depth` livelli sotto la home, in ampiezza (prima le più vicine)."""
        deadline = time.monotonic() + MAX_SECONDS
        found: list[Path] = []
        level = [self.home]
        for _depth in range(self.depth):
            following = []
            for folder in level:
                if time.monotonic() > deadline or len(found) >= MAX_FOLDERS:
                    return found
                for child in self._children(folder):
                    found.append(child)
                    following.append(child)
            level = following
        return found

    @staticmethod
    def _children(folder: Path) -> list[Path]:
        try:
            with os.scandir(folder) as entries:
                return [Path(e.path) for e in entries
                        if e.is_dir(follow_symlinks=False) and not e.name.startswith(".")
                        and e.name not in SKIP_NAMES and not e.name.lower().endswith(SKIP_SUFFIXES)]
        except OSError:
            return []
