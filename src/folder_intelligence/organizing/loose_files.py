"""Quali file riordinare e dove: quelli sparsi (al primo livello, o appoggiati direttamente dentro una
cartella come "Nextip"). Ciò che sta già in una sottocartella è considerato a posto e resta com'è.
Ogni cartella di primo livello è un gruppo a sé (un lavoro, un cliente): i suoi file restano dentro."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from ..models import FileInfo

EXISTING_DEPTH = 2   # sottocartelle che ci sono già, proposte come destinazione (dentro il gruppo)


@dataclass
class FileGroup:
    base: Path                                          # la cartella dentro cui si riordina
    indexes: list[int] = field(default_factory=list)    # posizione dei file sparsi nell'elenco completo
    existing: list[str] = field(default_factory=list)   # sottocartelle già presenti (relative a `base`)


class LooseFiles:
    @staticmethod
    def groups(files: list[FileInfo], root: Path) -> list[FileGroup]:
        by_base: dict[Path, FileGroup] = {}
        folders: dict[Path, set[str]] = {}
        for i, f in enumerate(files):
            parts = f.path.relative_to(root).parts
            base = root if len(parts) == 1 else root / parts[0]
            inner = parts[1:-1] if len(parts) > 1 else parts[:-1]
            for depth in range(1, min(len(inner), EXISTING_DEPTH) + 1):
                folders.setdefault(base, set()).add("/".join(inner[:depth]))
            if len(parts) > 1:   # anche la cartella di primo livello è una destinazione per i file sparsi in cima
                folders.setdefault(root, set()).add(parts[0])
            if len(parts) <= 2:
                by_base.setdefault(base, FileGroup(base)).indexes.append(i)
        groups = sorted(by_base.values(), key=lambda g: (g.base != root, g.base.name.lower()))
        for group in groups:
            group.existing = sorted(folders.get(group.base, set()), key=str.lower)
        return groups
