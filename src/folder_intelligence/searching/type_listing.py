"""Elenca i file di un tipo ("i modelli AI in ~/Progetti", "i vocali"): dal disco, non dal testo indicizzato.

Con una cartella nominata si guarda tutta la cartella (anche i file mai indicizzati, come i pesi dei modelli
da gigabyte); senza, i file dell'indice di quel tipo e quelli che Spotlight conosce nella home."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .file_kinds import FileKinds

SPOTLIGHT_LIMIT = 400


class TypeListing:
    def __init__(self, index: Any) -> None:
        self.index = index

    async def find(self, kinds: tuple[str, ...], scan_files: list[Any] | None, recent: bool = False) -> list[Path]:
        if scan_files is not None:
            found = [f.path for f in scan_files if not f.cloud_only and FileKinds.matches(f.path, kinds)]
        else:
            found = self._indexed(kinds) + await self._spotlight(kinds)
            found = [p for p in dict.fromkeys(found) if p.exists() and FileKinds.matches(p, kinds)]
        return sorted(found, key=lambda p: _order(p, kinds, recent))

    def _indexed(self, kinds: tuple[str, ...]) -> list[Path]:
        exts = sorted(FileKinds.extensions(kinds))
        marks = ",".join("?" * len(exts))
        with self.index.conn() as c:
            rows = c.execute(f"SELECT path FROM docs WHERE ext IN ({marks})", exts).fetchall()
        return [Path(r["path"]) for r in rows]

    @staticmethod
    async def _spotlight(kinds: tuple[str, ...]) -> list[Path]:
        from .. import shell

        names = " || ".join(f'kMDItemFSName == "*{ext}"c' for ext in sorted(FileKinds.extensions(kinds)))
        library = str(Path.home() / "Library") + "/"
        return [p for p in await shell.mdfind(names, Path.home(), SPOTLIGHT_LIMIT)
                if not str(p).startswith(library) and p.is_file()]


def _order(path: Path, kinds: tuple[str, ...], recent: bool) -> tuple:
    try:
        st = path.stat()
    except OSError:
        return (1, 0)
    if FileKinds.biggest_first(kinds) and not recent:
        return (0, -st.st_size)   # dei modelli interessa prima il più pesante
    return (0, -st.st_mtime)
