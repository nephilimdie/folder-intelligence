"""Cartelle conosciute dall'app: completamento (Trie + Levenshtein) e risoluzione dei nomi scritti."""

from __future__ import annotations

from .folder_directory import FolderDirectory
from .folder_source import FolderSource
from .home_folder_scanner import HomeFolderScanner
from .known_folder import KnownFolder

_shared = FolderDirectory()


def directory() -> FolderDirectory:
    """L'elenco condiviso del processo (la chat gli collega il suo indice con `attach`)."""
    return _shared


def scan_home(depth: int = 4) -> int:
    """Scansiona le cartelle della home (in un thread, all'avvio) e le aggiunge ai suggerimenti."""
    paths = HomeFolderScanner(depth=depth).scan()
    _shared.use_home_scan(paths)
    return len(paths)


def attach(index) -> None:
    _shared.index = index
    _shared._built = (0.0, None)


__all__ = ["FolderDirectory", "FolderSource", "HomeFolderScanner", "KnownFolder", "attach", "directory", "scan_home"]
