"""Dove cercare i duplicati: ovunque per default (le cartelle dove di solito finiscono le copie),
solo nella cartella indicata se la nomini.

Un PDF scaricato in Downloads e salvato anche in Documenti è un doppione: cercando solo in
Downloads non si vedrebbe mai.
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

from .models import ScanResult

MAX_AGE = 120   # s: oltre, i file potrebbero essere cambiati dal Finder → si rifà
_KEY = "duplicates_scan"


def default_roots(working: Path | None = None) -> list[Path]:
    """Downloads, Scrivania, Documenti, iCloud Drive, cartelle sorvegliate e la cartella di lavoro,
    senza sovrapposizioni. FI_DUPLICATE_ROOTS (percorsi separati da ':') sostituisce l'elenco."""
    from . import settings

    home = Path.home()
    custom = os.environ.get("FI_DUPLICATE_ROOTS")
    if custom is not None:
        candidates = [Path(p).expanduser() for p in custom.split(os.pathsep) if p]
    else:
        candidates = [home / "Downloads", home / "Desktop", home / "Documents",
                      home / "Library" / "Mobile Documents" / "com~apple~CloudDocs",
                      *(Path(f) for f in settings.load().watched_folders)]
    if working is not None:
        candidates.append(working)
    roots: list[Path] = []
    for p in sorted({c.resolve() for c in candidates if c.is_dir()}, key=lambda p: len(p.parts)):
        if not any(r in p.parents for r in roots):   # una cartella dentro un'altra già presa
            roots.append(p)
    return roots


async def everywhere(ctx: Any, refresh: bool = False) -> ScanResult:
    """Una sola scansione con i file di tutte le cartelle (ricordata per 'cancella i duplicati')."""
    cached = ctx.shared.get(_KEY)
    if cached is not None and not refresh and time.time() - cached.created < MAX_AGE:
        return cached
    files, seen, errors = [], set(), []
    for root in default_roots(getattr(ctx, "directory", None)):
        scan = await ctx.get_scan(root, refresh=refresh)
        for f in scan.files:
            if f.path not in seen:
                seen.add(f.path)
                files.append(f)
        errors += scan.errors
    merged = ScanResult(root=Path.home(), files=files, duplicates=[], errors=errors)
    await ctx.get_duplicates(merged)
    ctx.shared[_KEY] = merged
    return merged
