"""Indicizzazione automatica dentro la chat, quando è aperta ma ferma.

Mentre la chat è aperta tiene l'indice cifrato per sé, quindi il servizio in background resta
in pausa. Questo lavoratore fa lo stesso lavoro del servizio dentro la chat, con il suo indice e la
sua AI, e solo quando:
- l'indicizzazione automatica è attiva nelle impostazioni e ci sono cartelle sorvegliate;
- nella chat non c'è nulla in corso e non scrivi da almeno CHAT_IDLE_SECONDS;
- il Mac è alimentato (se richiesto) e non è impegnato in altro.

Appena scrivi un tasto si ferma dopo il file in corso; riparte da solo quando torni inattivo.
"""

from __future__ import annotations

import asyncio
import threading
import time
from pathlib import Path
from typing import Any, Callable

CHAT_IDLE_SECONDS = 60
BATCH = 8
SIGNATURE_BATCH = 150     # firme delle foto calcolate per ogni turno di lavoro a chat ferma
RESCAN_SECONDS = 60        # ogni minuto si legge il registro delle modifiche di macOS (FSEvents)
POWER_CHECK_SECONDS = 60


class IdleIndexer:
    def __init__(self, assistant: Any, busy: Callable[[], bool], on_change: Callable[[], None] = lambda: None,
                 idle_seconds: float = CHAT_IDLE_SECONDS,
                 on_message: Callable[[str], None] = lambda _msg: None) -> None:
        self.assistant = assistant
        self.on_message = on_message          # domande in chat (es. "chi è il gruppo 4?")
        self._asked: set[int] = set()
        self.busy = busy                      # True se la chat sta facendo qualcosa (attività, conferme)
        self.on_change = on_change
        self.idle_seconds = idle_seconds
        self.last_activity = time.monotonic()
        self.cancel: threading.Event | None = None
        # stato per il box: phase = off | waiting | paused | scan | enrich | done
        self.state: dict[str, Any] = {"phase": "waiting"}
        self._last_scan = 0.0
        self._power: tuple[float, bool] = (0.0, True)

    # ------------------------------------------------------------------ eventi della chat
    def touch(self) -> None:
        """Hai scritto o inviato qualcosa: il lavoro si ferma dopo il file in corso."""
        self.last_activity = time.monotonic()
        if self.cancel is not None:
            self.cancel.set()

    def _set(self, **state: Any) -> None:
        if state != self.state:
            self.state = state
            self.on_change()

    # ------------------------------------------------------------------ condizioni
    def _on_power(self) -> bool:
        from . import background

        now = time.monotonic()
        if now - self._power[0] > POWER_CHECK_SECONDS:
            self._power = (now, background.on_ac_power())
        return self._power[1]

    def can_work(self) -> tuple[bool, str]:
        from . import settings

        prefs = settings.load()
        if not prefs.background_enabled or not prefs.watched_folders:
            return False, "off"
        if self.busy() or time.monotonic() - self.last_activity < self.idle_seconds:
            return False, "chat-active"
        if prefs.require_ac_power and not self._on_power():
            return False, "battery"
        if not settings.system_is_free():
            return False, "busy"
        return True, ""

    # ------------------------------------------------------------------ lavoro
    async def run_forever(self, interval: float = 3.0) -> None:
        while True:
            await asyncio.sleep(interval)
            try:
                await self.step()
            except asyncio.CancelledError:
                raise
            except Exception:
                self._set(phase="waiting")  # un errore qui non deve mai disturbare la chat
                await asyncio.sleep(30)

    async def step(self) -> int:
        """Un giro: se si può, un blocco di lavoro. Restituisce i file completati."""
        ok, why = self.can_work()
        if not ok:
            if self.state.get("phase") not in ("done",) or why == "off":
                self._set(phase="off" if why == "off" else "paused" if why in ("battery", "busy") else "waiting",
                          reason=why)
            return 0
        from . import background, results, settings
        from .scanner import scan_directory
        from .threads import Cancelled, run_blocking

        di = self.assistant.intelligence
        cancel = threading.Event()
        self.cancel = cancel
        done = 0
        try:
            # 1) modifiche ai file dal registro di macOS (anche quelle fatte ad app chiusa); la prima volta,
            #    o senza registro, si leggono per intero le cartelle sorvegliate
            if time.monotonic() - self._last_scan > RESCAN_SECONDS:
                from .watching import ChangeTracker

                report = await ChangeTracker(di).catch_up(cancel)
                new = report.updated
                if report.first_run:
                    for folder in settings.load().watched_folders:
                        root = Path(folder)
                        if cancel.is_set() or not root.is_dir():
                            continue
                        self._set(phase="scan", folder=root.name)
                        scan = await run_blocking(scan_directory, root)
                        stats = await di.analyze_many([f.path for f in scan.files], deep=False, cancel=cancel)
                        di.index.remove_missing(root)
                        new += stats.analyzed
                if cancel.is_set():
                    return 0
                self._last_scan = time.monotonic()
                if new:
                    background._event("scanned", new)
                self._set(phase="saved")
                tagged = await results.refresh_saved(di)
                if tagged:
                    background._event("tagged", tagged)
            # 2) volti nelle foto prima della lettura con l'AI: costano poco (~0,2 s a foto) e altrimenti
            #    aspetterebbero ore, finché l'AI non ha letto tutti i file nuovi
            photos = await self._people(di, cancel)
            if photos:
                return photos
            # 3) comprensione con l'AI dei file in attesa, un piccolo blocco alla volta
            pending = [p for p in di.pending_enrichment(limit=BATCH) if p.exists()]
            if not pending:
                signed = await self._photo_signatures(di, cancel)
                return signed if signed else await self._reembed(di, cancel)
            remaining = len(di.pending_enrichment())

            def progress(_phase, n, total, name=""):
                self._set(phase="enrich", done=n, total=total, file=str(name), remaining=remaining)

            progress("enrich", 0, len(pending))
            try:
                stats = await di.analyze_many(pending, force=True, deep=True, cancel=cancel, phase="enrich",
                                              progress=progress)
                done = stats.analyzed
            except Cancelled:
                done = len(pending) - len([p for p in pending if str(p) in set(di.index.needs_enrichment())])
            if done > 0:
                background._event("enriched", done)
            di.index.flush(force=True)
            self._set(phase="waiting" if cancel.is_set() else "enrich-next", remaining=remaining - done)
            return done
        except Cancelled:
            return done
        finally:
            self.cancel = None

    async def _people(self, di, cancel: threading.Event) -> int:
        """3) scena, persone e volti delle foto già indicizzate; poi chiede chi sono i gruppi nuovi."""
        people = di.people
        pending = people.pending()
        if not pending:
            return 0
        self._set(phase="people", remaining=pending)
        done = await people.analyze_pending(limit=40, cancel=cancel,
                                            progress=lambda n: self._set(phase="people", remaining=pending - n))
        self._ask_names(people)
        return done

    def _ask_names(self, people) -> None:
        from .i18n import _

        new = next((g for g in people.groups_to_name(limit=5) if g.id not in self._asked), None)
        if new is None:
            return
        self._asked.add(new.id)
        what = _("idle_indexer.same_animal") if new.kind.is_pet else _("idle_indexer.same_person")
        self.on_message(_("idle_indexer.found_photos_group_who_type_show", what=what, n=new.photos, id=new.id))

    async def _photo_signatures(self, di, cancel: threading.Event) -> int:
        """Firme visive delle foto (per "trova questa foto"), un blocco alla volta: la ricerca è subito veloce."""
        from .photo_search import PhotoFinder
        from .threads import run_blocking

        finder = PhotoFinder(di.index)

        def progress(_phase: str, n: int, total: int) -> None:
            if total:
                self._set(phase="photos", remaining=total - n)

        done = await run_blocking(finder.signatures, finder.candidates(), progress, cancel, SIGNATURE_BATCH)
        if done:
            di.index.flush(force=True)
        return done

    async def _reembed(self, di, cancel: threading.Event) -> int:
        """3) vettori mancanti (es. dopo un cambio del modello di ricerca), un blocco alla volta."""
        from .vectors import EmbeddingStore, Reembedder

        store = EmbeddingStore(di.index)
        missing = store.count_missing()
        if not missing:
            self._set(phase="done")
            return 0
        self._set(phase="vectors", remaining=missing)
        done = await Reembedder(store, di.ai).run(cancel=cancel)
        if done:
            di.index.flush(force=True)
        if not done:
            self._set(phase="done")  # niente motore per i vettori: non si insiste
        return done
