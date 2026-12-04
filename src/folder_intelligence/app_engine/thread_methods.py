"""Le ricerche dell'app come fili di conversazione: ognuna ha la sua sessione (la sua ultima ricerca,
le sue domande), così una domanda di seguito ("solo quelle del 2022") raffina quella ricerca e non
un'altra, e più ricerche lavorano insieme in background. Le domande restano nello storico cifrato."""

from __future__ import annotations

from collections import OrderedDict
from typing import Any, Awaitable, Callable

Method = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]
KEPT_SESSIONS = 20


class ThreadMethods:
    def __init__(self, server: Any) -> None:
        from ..results.search_threads import SearchThreadRepository

        self.server = server
        self.repository = SearchThreadRepository()
        self._sessions: OrderedDict[str, Any] = OrderedDict()

    def methods(self) -> dict[str, Method]:
        return {"search_threads": self.threads, "search_thread_forget": self.forget}

    def session(self, thread: str | None) -> Any:
        """La sessione di una ricerca (nuova al primo uso); senza ricerca, quella comune."""
        assistant = self.server.assistant
        if not thread:
            return assistant.fork()
        if thread not in self._sessions:
            self._sessions[thread] = assistant.session()
            while len(self._sessions) > KEPT_SESSIONS:
                self._sessions.popitem(last=False)
        self._sessions.move_to_end(thread)
        return self._sessions[thread].fork()

    def record(self, thread: str | None, question: str, job: Any) -> None:
        """A lavoro finito: la domanda entra nello storico della sua ricerca, con quanti file ha trovato."""
        if not thread:
            return

        def done(_task: Any) -> None:
            found = getattr(job.ctx, "last_results", None)
            total = len(found.visible()) if found is not None and job.result_data.get("open_results") else None
            try:
                self.repository.record(thread, question, total)
            except Exception:
                pass

        job.task.add_done_callback(done)

    async def threads(self, params: dict[str, Any]) -> dict[str, Any]:
        return {"threads": self.repository.list(int(params.get("limit", 40)))}

    async def forget(self, params: dict[str, Any]) -> dict[str, Any]:
        thread = str(params.get("id", ""))
        self.repository.forget(thread)
        self._sessions.pop(thread, None)
        return {"forgotten": True}
