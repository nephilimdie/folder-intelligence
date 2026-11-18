"""Servizio in background: completa la comprensione dei file quando non usi il Mac.

Gira come LaunchAgent di macOS (`folder-intelligence --install-background`), con priorità bassa
(QoS "background": core efficienti, disco rallentato). Lavora solo se:
  - il Mac è collegato all'alimentazione,
  - non tocchi mouse e tastiera da almeno FI_IDLE_MINUTES minuti (default 5),
  - la chat e il server API non sono aperti (il lock dell'indice è libero).
Appena una condizione cade finisce il file in corso, salva l'indice cifrato e si mette in pausa,
liberando la memoria dei modelli. Al prossimo avvio la chat dice cosa ha completato.

Nei log scrive solo conteggi, mai nomi o contenuti dei file.
"""

from __future__ import annotations

import asyncio
import json
import re
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path

from . import crypto
from .audit import app_home
from .locks import IndexLock, app_wants_index

PURPOSE = "background"
CHECK_SECONDS = 60
BATCH = 8


def idle_minutes_required() -> float:
    from . import settings

    return settings.idle_minutes()


# ------------------------------------------------------------------ condizioni
def on_ac_power() -> bool:
    try:
        out = subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return True  # non verificabile (es. Mac desktop senza pmset utile): si assume alimentato
    return "AC Power" in out or "Battery Power" not in out


def idle_seconds() -> float:
    """Secondi dall'ultimo uso di mouse/tastiera (HIDIdleTime, in nanosecondi)."""
    try:
        out = subprocess.run(["ioreg", "-c", "IOHIDSystem", "-d", "4"], capture_output=True, text=True,
                             timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return 0.0
    m = re.search(r'"HIDIdleTime"\s*=\s*(\d+)', out)
    return int(m.group(1)) / 1e9 if m else 0.0


def can_work() -> tuple[bool, str]:
    from . import settings

    prefs = settings.load()
    if app_wants_index():
        return False, "app"
    if prefs.require_ac_power and not on_ac_power():
        return False, "battery"
    if idle_seconds() < idle_minutes_required() * 60:
        return False, "user-active"
    if not settings.system_is_free():
        return False, "busy"  # il Mac sta lavorando ad altro
    return True, ""


# ------------------------------------------------------------------ resoconto
def _status_path() -> Path:
    return app_home() / "background.enc"


def _load_status() -> dict:
    try:
        return json.loads(crypto.read_encrypted(_status_path(), PURPOSE))
    except Exception:
        return {"unreported": 0, "total": 0}


def _record(n: int) -> None:
    st = _load_status()
    st["unreported"] = st.get("unreported", 0) + n
    st["total"] = st.get("total", 0) + n
    st["last_run"] = datetime.now().isoformat(timespec="seconds")
    crypto.write_encrypted(_status_path(), json.dumps(st).encode(), PURPOSE)


MAX_EVENTS = 6
_last_live = 0.0


def _save_status(st: dict) -> None:
    try:
        crypto.write_encrypted(_status_path(), json.dumps(st).encode(), PURPOSE)
    except Exception:
        pass


def _live(phase: str, force: bool = True, **info) -> None:
    """Stato del servizio in questo momento, letto dal box "Indicizzazione automatica" della chat.

    phase: "scan" (cartelle sorvegliate), "tag" (ricerche salvate), "enrich" (comprensione AI),
    "idle" (niente da fare), "paused" (info["reason"]: app, battery, user-active, busy).
    Gli aggiornamenti di avanzamento si scrivono al massimo ogni 3 secondi."""
    global _last_live
    now = time.monotonic()
    if not force and now - _last_live < 3:
        return
    _last_live = now
    st = _load_status()
    st["live"] = {"phase": phase, "at": datetime.now().isoformat(timespec="seconds"), **info}
    _save_status(st)


def _event(code: str, n: int = 0) -> None:
    """Evento per la cronologia del box: codici, non frasi (la chat li traduce nella sua lingua)."""
    st = _load_status()
    events = st.setdefault("events", [])
    events.append({"at": datetime.now().isoformat(timespec="seconds"), "code": code, "n": n})
    del events[:-MAX_EVENTS]
    _save_status(st)


def snapshot() -> dict:
    """Stato per la chat e le API, senza comandi di sistema (si può leggere a ogni ridisegno)."""
    st = _load_status()
    return {"installed": plist_path().exists(), "live": st.get("live") or {}, "events": st.get("events", []),
            "total_completed": st.get("total", 0), "last_run": st.get("last_run")}


def take_report() -> int:
    """Quanti file ha completato il servizio dall'ultima volta che l'hai aperta (e azzera)."""
    st = _load_status()
    n = int(st.get("unreported", 0))
    if n:
        st["unreported"] = 0
        try:
            crypto.write_encrypted(_status_path(), json.dumps(st).encode(), PURPOSE)
        except Exception:
            pass
    return n


# ------------------------------------------------------------------ servizio
def _log(msg: str) -> None:
    print(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}", flush=True)


async def run_service(once: bool = False, ai=None) -> int:
    """Ciclo del servizio. `once=True`: un solo blocco (test e prove manuali)."""
    from .ai import create_ai
    from .index import Index
    from .intelligence import DocumentIntelligence
    from .threads import Cancelled

    paused_reason = None
    while True:
        ok, why = can_work()
        if not ok:
            if ai is not None and why != paused_reason and hasattr(ai, "close"):
                ai.close()  # libera la memoria dei modelli mentre usi il Mac
            if why != paused_reason:
                _log(f"pausa ({why})")
                _live("paused", reason=why)
                paused_reason = why
            if once:
                return 0
            await asyncio.sleep(CHECK_SECONDS)
            continue
        lock = IndexLock()
        if not lock.acquire(blocking=False):
            if once:
                return 0
            await asyncio.sleep(CHECK_SECONDS)
            continue
        paused_reason = None
        # un solo segnale di stop per tutto il blocco: la chat chiede l'indice o torni al Mac
        stop = threading.Event()
        threading.Thread(target=_watch, args=(stop,), daemon=True).start()
        try:
            ai = ai or create_ai()
            index = Index()  # ricaricato dal disco: contiene il lavoro della chat
            di = DocumentIntelligence(ai, index=index)
            # 1) cartelle scelte nelle impostazioni: file nuovi o modificati (anche dal Finder)
            #    diventano subito cercabili; i file cancellati escono dall'indice
            from .watching import ChangeTracker

            report = await ChangeTracker(di).catch_up(stop)   # modifiche dal registro di macOS
            new = report.updated + (await _refresh_watched(di, stop) if report.first_run else 0)
            if new:
                _log(f"cartelle sorvegliate: {new} file nuovi o modificati resi cercabili")
                _event("scanned", new)
            # 2) ricerche salvate messe nel Finder: i file nuovi che corrispondono si aggiungono
            from . import results

            _live("tag")
            tagged = await results.refresh_saved(di)
            if tagged:
                _log(f"ricerche salvate: {tagged} file nuovi aggiunti nel Finder")
                _event("tagged", tagged)
            # 3) comprensione con l'AI dei file in attesa
            pending = [p for p in di.pending_enrichment(limit=BATCH) if p.exists()]
            vectors = 0
            if not pending:  # scena, persone e volti delle foto (i nomi li chiede la chat)
                photos = await di.people.analyze_pending(limit=100, cancel=stop)
                if photos:
                    _log(f"foto: {photos} analizzate (scena, persone, volti)")
            if not pending:
                from .vectors import EmbeddingStore, Reembedder

                vectors = await Reembedder(EmbeddingStore(index), ai).run(limit=256, cancel=stop)
                if vectors:
                    _log(f"ricerca per significato: {vectors} vettori ricalcolati")
            if not pending:
                _log("niente da completare")
                _live("idle")
                index.flush(force=True)
            else:
                cancel = stop
                try:
                    def progress(_phase, done, total, name=""):
                        _live("enrich", force=False, done=done, total=total, file=str(name))

                    _live("enrich", done=0, total=len(pending))
                    stats = await di.analyze_many(pending, force=True, deep=True, cancel=cancel, phase="enrich",
                                                  progress=progress)
                    done = stats.analyzed
                except Cancelled:
                    done = len(pending) - len(di.pending_enrichment(limit=BATCH))
                finally:
                    index.flush(force=True)
                if done > 0:
                    _record(done)
                    _event("enriched", done)
                _live("idle" if not di.pending_enrichment(limit=1) else "between")
                _log(f"completati {done} file, {len(di.pending_enrichment())} ancora in attesa")
            del di, index
        finally:
            stop.set()  # ferma anche il controllo in parallelo
            lock.release()
        if once:
            return 0
        await asyncio.sleep(CHECK_SECONDS if pending or vectors else CHECK_SECONDS * 10)


async def _refresh_watched(di, cancel: threading.Event | None = None) -> int:
    from . import settings
    from .scanner import scan_directory
    from .threads import Cancelled, run_blocking

    total = 0
    for folder in settings.load().watched_folders:
        root = Path(folder)
        if not root.is_dir() or (cancel is not None and cancel.is_set()) or not can_work()[0]:
            continue
        _live("scan", folder=root.name)
        scan = await run_blocking(scan_directory, root)
        try:
            stats = await di.analyze_many([f.path for f in scan.files], deep=False, cancel=cancel)
        except Cancelled:
            break  # quello già letto resta (si salva sotto); il resto al prossimo giro
        di.index.remove_missing(root)
        total += stats.analyzed
    if total:
        di.index.flush(force=True)
    return total


def _watch(cancel: threading.Event) -> None:
    """Ferma il blocco appena torni al Mac, stacchi l'alimentazione o apri la chat."""
    while not cancel.is_set():
        ok, _why = can_work()
        if not ok:
            cancel.set()
            return
        time.sleep(2)


# il LaunchAgent (installa, togli, stato) sta in launch_agent.py
from .launch_agent import install, plist_content, plist_path, status, uninstall  # noqa: E402

__all__ = ["install", "plist_content", "plist_path", "status", "uninstall"]
