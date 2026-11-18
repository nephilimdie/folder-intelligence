"""Tiene l'indice allineato alle modifiche dei file, anche a quelle fatte mentre l'app era chiusa.

Ad ogni `catch_up` si chiede al registro di macOS cosa è cambiato dall'ultimo segnalibro, sotto le
cartelle che interessano (sorvegliate e con file indicizzati): file nuovi o modificati vengono letti
col passo veloce, quelli cancellati escono dall'indice; se la storia è incompleta la cartella viene
ricontrollata tutta.
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

from .change_journal import ChangeJournal
from .change_kind import ChangeKind
from .change_report import ChangeReport
from .folder_change import FolderChange
from .fsevents_journal import FsEventsJournal
from .journal_repository import JournalRepository

ROOT_DEPTH = 2   # le cartelle indicizzate si raggruppano a ~/X/Y per tenere corto l'elenco da seguire


class ChangeTracker:
    def __init__(self, intelligence: Any, journal: ChangeJournal | None = None,
                 repository: JournalRepository | None = None) -> None:
        self.intelligence = intelligence
        self.journal = journal or FsEventsJournal()
        self.repository = repository or JournalRepository()

    # ------------------------------------------------------------ cosa seguire
    def roots(self) -> list[Path]:
        from .. import settings

        home = Path.home()
        found = {Path(f) for f in settings.load().watched_folders}
        try:
            with self.intelligence.index.conn() as c:
                parents = {Path(r["path"]).parent for r in c.execute("SELECT path FROM docs")}
        except Exception:
            parents = set()
        for parent in parents:
            if home in parent.parents:
                rel = parent.relative_to(home).parts[:ROOT_DEPTH]
                found.add(home.joinpath(*rel))
            else:
                found.add(parent)
        existing = sorted((p for p in found if p.is_dir()), key=lambda p: len(p.parts))
        out: list[Path] = []
        for p in existing:
            if not any(r == p or r in p.parents for r in out):
                out.append(p)
        return out

    # ------------------------------------------------------------ aggiornamento
    async def catch_up(self, cancel: threading.Event | None = None) -> ChangeReport:
        """Applica le modifiche dall'ultimo segnalibro. `first_run`: nessun segnalibro (si parte da ora)."""
        from ..threads import run_blocking

        if not self.journal.available():
            return ChangeReport(first_run=True)
        now = self.journal.current_id()   # preso prima di leggere: niente si perde tra lettura e salvataggio
        since = self.repository.last_id()
        roots = self.roots()
        if since is None or not roots:
            self.repository.save(now, roots)
            return ChangeReport(first_run=since is None)
        known = self.repository.known_roots()
        changes = await run_blocking(self.journal.changes_since, roots, since, timeout=60)
        changes += [FolderChange(r, ChangeKind.RESCAN, True) for r in roots
                    if str(r) not in known and not any(Path(k) in r.parents for k in known)]
        report = await self.apply(changes, cancel)
        if cancel is None or not cancel.is_set():
            self.repository.save(now, roots)
        return report

    async def apply(self, changes: list[FolderChange], cancel: threading.Event | None = None) -> ChangeReport:
        from ..scanner import scan_directory
        from ..threads import run_blocking

        report = ChangeReport()
        files: list[Path] = []
        touched: set[Path] = set()
        for change in changes:
            if _hidden(change.path):
                continue
            if change.kind is ChangeKind.REMOVED:
                touched.add(change.path.parent)
            elif change.kind is ChangeKind.RESCAN or change.is_dir:
                if change.kind is ChangeKind.RESCAN:
                    report.rescanned.append(str(change.path))
                scan = await run_blocking(scan_directory, change.path)
                files += [f.path for f in scan.files]
                touched.add(change.path)
            elif change.path.is_file():
                files.append(change.path)
        index = self.intelligence.index
        for folder in touched:
            report.removed += index.remove_missing(folder)
        if files:
            stats = await self.intelligence.analyze_many(sorted(set(files)), deep=False, cancel=cancel)
            report.updated = stats.analyzed
        if report.anything:
            index.flush(force=True)
        return report


def _hidden(path: Path) -> bool:
    """Cartelle nascoste, pacchetti delle app e file temporanei non interessano l'indice."""
    from ..scanner import BUNDLE_SUFFIXES

    parts = path.parts
    return any(p.startswith(".") for p in parts) or any(Path(p).suffix.lower() in BUNDLE_SUFFIXES for p in parts[:-1]) \
        or path.name.endswith(("~", ".tmp", ".part", ".crdownload", ".download"))
