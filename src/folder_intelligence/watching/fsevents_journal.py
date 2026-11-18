"""Registro delle modifiche di macOS (FSEvents): conservato dal sistema anche ad app chiusa.

Si chiede "cosa è cambiato sotto queste cartelle dal numero X" e macOS ripete gli eventi registrati
(creazioni, modifiche, rinomine, cancellazioni) fino al segnale di fine storia.
"""

from __future__ import annotations

import importlib.util
import sys
import time
from pathlib import Path

from .change_journal import ChangeJournal
from .change_kind import ChangeKind
from .folder_change import FolderChange

REPLAY_TIMEOUT = 30.0
# flag di FSEvents (CoreServices/FSEvents.h)
MUST_SCAN = 0x1 | 0x2 | 0x4 | 0x8 | 0x20     # sottocartelle da riscansionare, eventi persi, id azzerati, radice cambiata
HISTORY_DONE = 0x10
IS_DIR = 0x20000


class FsEventsJournal(ChangeJournal):
    def available(self) -> bool:
        return sys.platform == "darwin" and importlib.util.find_spec("FSEvents") is not None

    def current_id(self) -> int:
        import FSEvents

        return int(FSEvents.FSEventsGetCurrentEventId())

    def changes_since(self, roots: list[Path], since: int) -> list[FolderChange]:
        import FSEvents

        events: list[tuple[str, int]] = []
        finished = [False]

        def collect(_stream, _info, _count, paths, flags, _ids) -> None:
            for path, flag in zip(paths, flags):
                if flag & HISTORY_DONE:
                    finished[0] = True
                else:
                    events.append((str(path), int(flag)))

        stream = FSEvents.FSEventStreamCreate(
            None, collect, None, [str(r) for r in roots], since, 0.1,
            FSEvents.kFSEventStreamCreateFlagFileEvents | FSEvents.kFSEventStreamCreateFlagNoDefer
            | FSEvents.kFSEventStreamCreateFlagUseCFTypes)
        if stream is None:
            return [FolderChange(r, ChangeKind.RESCAN, True) for r in roots]
        FSEvents.FSEventStreamScheduleWithRunLoop(stream, FSEvents.CFRunLoopGetCurrent(), FSEvents.kCFRunLoopDefaultMode)
        FSEvents.FSEventStreamStart(stream)
        deadline = time.monotonic() + REPLAY_TIMEOUT
        try:
            while not finished[0] and time.monotonic() < deadline:
                FSEvents.CFRunLoopRunInMode(FSEvents.kCFRunLoopDefaultMode, 0.2, False)
        finally:
            FSEvents.FSEventStreamStop(stream)
            FSEvents.FSEventStreamInvalidate(stream)
            FSEvents.FSEventStreamRelease(stream)
        if not finished[0]:
            return [FolderChange(r, ChangeKind.RESCAN, True) for r in roots]
        return self._summarize(events)

    @staticmethod
    def _summarize(events: list[tuple[str, int]]) -> list[FolderChange]:
        """Un risultato per percorso, secondo lo stato finale (esiste ancora o no)."""
        last: dict[str, int] = {}
        for path, flag in events:
            last[path] = last.get(path, 0) | flag
        out = []
        for path, flag in last.items():
            p = Path(path)
            if flag & MUST_SCAN:
                out.append(FolderChange(p if flag & IS_DIR or not p.is_file() else p.parent, ChangeKind.RESCAN, True))
            elif p.exists():
                out.append(FolderChange(p, ChangeKind.UPDATED, p.is_dir()))
            else:
                out.append(FolderChange(p, ChangeKind.REMOVED, bool(flag & IS_DIR)))
        return out
