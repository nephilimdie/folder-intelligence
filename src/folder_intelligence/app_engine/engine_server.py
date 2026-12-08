"""Il motore al servizio dell'app Mac: legge le richieste dal canale e risponde.

Richiesta  {"id": 1, "method": "ask", "params": {"text": "le fatture di marzo"}}
Risposta   {"id": 1, "result": {...}}  oppure  {"id": 1, "error": {"message": "..."}}
Eventi     {"event": "jobs", ...} avanzamento · {"event": "job_done", "job": {...}} risposta completa
           · {"event": "notice", "text": ...} messaggi intermedi · {"event": "ready", ...} all'avvio

Metodi: hello, warm (pannello aperto: carica il modello AI), models / set_model (modello che capisce
le richieste), ask, answer (sì/no a una domanda in sospeso), cancel, quick (risultati mentre
si scrive, solo dall'indice: niente modello AI), shutdown.
"""

from __future__ import annotations

import asyncio
import json
import signal
import sys
from typing import Any, Awaitable, Callable

from .. import __version__
from ..i18n import lang
from ..jobs import JobManager
from .channel import Channel
from .job_view import JobView

QUICK_LIMIT = 8
EVENT_DELAY = 0.15      # al massimo ~7 aggiornamenti al secondo verso l'app
YIELD_CHECK = 1.0       # ogni quanto guardiamo se la chat nel terminale aspetta l'indice


class EngineServer:
    def __init__(self, assistant: Any, channel: Channel) -> None:
        self.assistant = assistant
        self.channel = channel
        self.jobs = JobManager()
        self._quick_seq = 0
        self._event_pending = False
        self._loop: asyncio.AbstractEventLoop | None = None
        self._reader: asyncio.StreamReader | None = None
        self._methods: dict[str, Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]] = {
            "hello": self.hello, "ask": self.ask, "answer": self.answer, "cancel": self.cancel,
            "quick": self.quick, "warm": self.warm, "models": self.models, "set_model": self.set_model,
            "shutdown": self.shutdown,
        }
        from .ai_watch import AIWatch

        self.ai_watch = AIWatch(assistant.ai, lambda state: self.channel.event("ai", **state))
        self._methods["ai_status"] = lambda params: self.ai_watch.check(fresh=bool(params.get("fresh")))
        from .background_progress import BackgroundProgress
        from .organize_methods import OrganizeMethods
        from .people_methods import PeopleMethods
        from .place_methods import PlaceMethods

        self.background = BackgroundProgress()
        from .photo_methods import PhotoMethods

        self._methods.update(PhotoMethods(self).methods())
        self._methods.update(PeopleMethods(self).methods())
        from .contacts_methods import ContactsMethods

        self._methods.update(ContactsMethods(self).methods())
        from .address_book_methods import AddressBookMethods

        self.address_book = AddressBookMethods(self)
        self._methods.update(self.address_book.methods())
        organize = OrganizeMethods(self)
        self._methods.update(organize.methods())
        from .talk_methods import TalkMethods

        self._methods.update(TalkMethods(organize).methods())
        self._methods.update(PlaceMethods(self).methods())
        from .thread_methods import ThreadMethods

        self.threads = ThreadMethods(self)
        self._methods.update(self.threads.methods())
        from ..idle_indexer import IdleIndexer

        # app aperta ma ferma: indicizza lei le cartelle sorvegliate (tiene lei l'indice)
        self.idle = IdleIndexer(assistant, busy=lambda: bool(self.jobs.active()),
                                on_change=self._jobs_changed,
                                on_message=lambda msg: self.channel.event("notice", text=msg))

    # ------------------------------------------------------------------ ciclo
    async def serve(self) -> int:
        self._loop = asyncio.get_running_loop()
        self.jobs.subscribe(self._jobs_changed)
        reader = self._reader = asyncio.StreamReader(limit=1 << 20)
        await self._loop.connect_read_pipe(lambda: asyncio.StreamReaderProtocol(reader), sys.stdin)
        # l'app che si chiude (o il Mac che si spegne) manda SIGTERM: si esce salvando l'indice
        self._loop.add_signal_handler(signal.SIGTERM, reader.feed_eof)
        self.channel.event("ready", version=__version__, language=lang(), ai=self.assistant.ai is not None)
        # il modello AI (≈10 GB) si carica solo quando apri il pannello: vedi warm()
        idle = asyncio.ensure_future(self.idle.run_forever())
        yielding = asyncio.ensure_future(self._yield_to_chat())
        watching = asyncio.ensure_future(self.ai_watch.run_forever())   # il modello locale: pronto o spento
        try:
            while line := await reader.readline():
                asyncio.ensure_future(self._dispatch(line))
        finally:   # l'app si è chiusa (o ha chiuso il canale): finiamo e salviamo
            self.jobs.cancel_all()
            for task in (idle, yielding, watching):
                task.cancel()
        return 0

    async def _dispatch(self, line: bytes) -> None:
        try:
            request = json.loads(line)
        except ValueError:
            return
        request_id = request.get("id")
        method = self._methods.get(request.get("method", ""))
        if method is None:
            self.channel.error(request_id, f"unknown method: {request.get('method')}")
            return
        try:
            self.channel.reply(request_id, await method(request.get("params") or {}))
        except Exception as e:  # noqa: BLE001 - riportato all'app
            self.channel.error(request_id, str(e) or e.__class__.__name__)

    # ------------------------------------------------------------------ metodi
    async def hello(self, _params: dict[str, Any]) -> dict[str, Any]:
        return {"version": __version__, "language": lang(), "ai": self.assistant.ai is not None,
                "folder": str(self.assistant.directory)}

    async def warm(self, _params: dict[str, Any]) -> dict[str, Any]:
        """Il pannello si è aperto: carichiamo il modello mentre scrivi (si libera da solo se resti fermo)."""
        asyncio.ensure_future(self.assistant.router.warm_up())
        return {"ok": True}

    async def models(self, _params: dict[str, Any]) -> dict[str, Any]:
        """Il modello che capisce le richieste (chat e router) e quelli tra cui scegliere."""
        from .. import settings

        return {"chat_model": settings.chat_model(), "choices": list(settings.CHAT_MODEL_CHOICES)}

    async def set_model(self, params: dict[str, Any]) -> dict[str, Any]:
        """Salva la scelta (vale anche per la chat nel terminale); l'app riavvia il motore per usarla."""
        from .. import settings

        model = str(params.get("model", ""))
        if model not in settings.CHAT_MODEL_CHOICES:
            raise ValueError(f"unknown model: {model}")
        settings.update(chat_model=model)
        return {"chat_model": model, "restart": True}

    async def ask(self, params: dict[str, Any]) -> dict[str, Any]:
        text = str(params.get("text", "")).strip()
        if not text:
            raise ValueError("empty request")
        self.idle.touch()
        thread = str(params.get("thread") or "") or None   # una ricerca dell'app: le domande di seguito la raffinano
        job = self._run(text, self.threads.session(thread))
        self.threads.record(thread, text, job)
        return {"job": job.id}

    async def answer(self, params: dict[str, Any]) -> dict[str, Any]:
        """Sì/no a una domanda in sospeso: stessa sessione (contiene l'azione da confermare)."""
        job = self.jobs.get(str(params.get("job", "")))
        if job is None or not job.confirmation:
            raise ValueError("nothing to confirm")
        job.confirmation = None
        self.jobs.touch()
        ctx = job.ctx
        ctx.cancel.clear()
        return {"job": self._run("sì" if params.get("yes") else "no", ctx, title=job.title).id}

    async def cancel(self, params: dict[str, Any]) -> dict[str, Any]:
        job = self.jobs.cancel(str(params.get("job", "")))
        return {"cancelled": job is not None}

    async def quick(self, params: dict[str, Any]) -> dict[str, Any]:
        """Risultati mentre si scrive: solo l'ultima richiesta conta, le precedenti si saltano."""
        self._quick_seq += 1
        seq = self._quick_seq
        await asyncio.sleep(0.05)
        text = str(params.get("text", "")).strip()
        if seq != self._quick_seq or len(text) < 2:
            return {"items": [], "stale": seq != self._quick_seq}
        self.idle.touch()
        found = await self._words(text)
        return {"items": [JobView.hit(h) for h in found.hits], "stale": seq != self._quick_seq}

    async def _words(self, text: str):
        """Solo le parole nell'indice (titoli e nomi prima, poi il testo): istantaneo, niente modello
        AI né Spotlight; quelli lavorano quando si preme Invio."""
        from ..index import query_terms
        from ..intelligence import Hit
        from ..results import ResultSet
        from ..threads import run_blocking

        index = self.assistant.intelligence.index
        need = len(query_terms(text))

        def lookup() -> list[Hit]:
            seen: dict[str, Hit] = {}
            for titles_only in (True, False):
                for path, score, snippet in index.fts(text, None, QUICK_LIMIT, min_match=need,
                                                      titles_only=titles_only):
                    clean = snippet.replace("«", "").replace("»", "")
                    seen.setdefault(path, Hit(path, score, index.get(path), "" if titles_only else clean))
            return list(seen.values())[:QUICK_LIMIT]

        return ResultSet.from_search(text, None, await run_blocking(lookup), index)

    async def shutdown(self, _params: dict[str, Any]) -> dict[str, Any]:
        self.jobs.cancel_all()
        if self._reader is not None:
            asyncio.get_running_loop().call_later(0.1, self._reader.feed_eof)
        return {"ok": True}

    async def _yield_to_chat(self) -> None:
        """La chat nel terminale chiede l'indice: a mani libere lo lasciamo (usciamo salvando);
        l'app riavvia il motore, che aspetta il suo turno finché la chat non si chiude."""
        from ..locks import app_wants_index

        while True:
            await asyncio.sleep(YIELD_CHECK)
            if app_wants_index() and not self.jobs.active():
                self.channel.event("yield", reason="index-wanted")
                if self._reader is not None:
                    self._reader.feed_eof()
                return

    # ------------------------------------------------------------------ attività
    def _run(self, text: str, ctx: Any, title: str | None = None):
        return self.start_job(title or text, ctx, lambda: ctx.handle(text))

    def start_job(self, title: str, ctx: Any, work: Callable[[], Awaitable[Any]], command: str = "chat"):
        """Un lavoro dell'app (una frase, una ricerca per foto…): avanzamento e risposta arrivano come eventi."""
        holder: dict[str, Any] = {}
        ctx.progress = lambda *a: holder["job"].progress(*a) if "job" in holder else None
        ctx.status = lambda msg: holder["job"].set_message(msg) if "job" in holder else None
        ctx.notify = lambda msg: self.channel.event("notice", text=msg)
        job = self.jobs.start(title, command, ctx, lambda _job: work())
        holder["job"] = job
        # la risposta completa (testo, file trovati, domanda) arriva una volta sola, a fine lavoro
        job.task.add_done_callback(lambda _t: self.channel.event("job_done", job=JobView.of(job)))
        return job

    def _jobs_changed(self) -> None:
        """Molti cambi ravvicinati (avanzamento) diventano un solo evento ogni EVENT_DELAY."""
        if self._event_pending or self._loop is None:
            return
        self._event_pending = True
        self._loop.call_soon_threadsafe(self._loop.call_later, EVENT_DELAY, self._send_jobs)

    def _send_jobs(self) -> None:
        self._event_pending = False
        self.channel.event("jobs", jobs=[JobView.of(j, full=False) for j in self.jobs.list()[:20]],
                           idle=dict(self.idle.state), background=self.background.of(self.idle.state))
