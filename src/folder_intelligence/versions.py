"""Versioni dello stesso file: stesso nome ("contratto.pdf", "contratto (1).pdf", "contratto_2.pdf")
ma contenuto diverso. Non sono copie: si mostrano per decidere, mai proposte per il Cestino."""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass

from .models import FileInfo

_SUFFIX = re.compile(r"(?:\s*\(\d+\)|[_-]\d{1,2}|\s+(?:copia|copy|copie|kopie)(?:\s*\d+)?)$", re.I)
MAX_GROUPS = 50


def base_name(f: FileInfo) -> str:
    """Nome senza i segni di copia: "contratto (1).pdf" → "contratto.pdf"."""
    stem = f.path.stem
    while True:
        cleaned = _SUFFIX.sub("", stem).strip()
        if cleaned == stem or not cleaned:
            break
        stem = cleaned
    return (stem + f.path.suffix).lower()


@dataclass(frozen=True)
class VersionGroup:
    name: str
    files: tuple[FileInfo, ...]       # dal più recente

    @property
    def newest(self) -> FileInfo:
        return self.files[0]


def find_versions(files: list[FileInfo], digests: dict) -> list[VersionGroup]:
    """Gruppi con lo stesso nome e almeno due contenuti diversi.

    `digests`: percorso → impronta per i file nei gruppi di duplicati. Due file dello stesso nome hanno
    lo stesso contenuto solo se sono nello stesso gruppo di duplicati (la ricerca dei duplicati ha già
    confrontato tutti i file della stessa dimensione)."""
    by_name: dict[str, list[FileInfo]] = defaultdict(list)
    for f in files:
        if not f.cloud_only and f.size_bytes > 0:
            by_name[base_name(f)].append(f)
    groups = []
    for name, members in by_name.items():
        contents = {digests.get(f.path, str(f.path)) for f in members}
        if len(members) >= 2 and len(contents) >= 2:
            groups.append(VersionGroup(name, tuple(sorted(members, key=lambda f: -f.modified))))
    groups.sort(key=lambda g: -len(g.files))
    return groups[:MAX_GROUPS]
