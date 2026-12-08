"""Il modello locale visto dall'app: pronto o spento (con il motivo e il motore).

Controllato ogni pochi secondi e annunciato solo quando cambia: se Ollama si spegne (un riavvio del
Mac, un crash) l'app lo dice subito, invece di rispondere "non ho capito" o restare a pensare."""

from __future__ import annotations

import asyncio
from typing import Any, Callable

from ..ai import TEXT

INTERVAL = 15.0   # secondi tra un controllo e l'altro (la verifica è una richiesta locale da pochi ms)


class AIWatch:
    def __init__(self, ai: Any, announce: Callable[[dict[str, Any]], None]) -> None:
        self.ai = ai
        self.announce = announce
        self.state: dict[str, Any] | None = None

    async def check(self, fresh: bool = False) -> dict[str, Any]:
        """Lo stato di adesso; `fresh` rifà la verifica da capo (es. appena avviato Ollama)."""
        state = await self._state(fresh)
        if state != self.state:
            self.state = state
            self.announce(state)
        return state

    async def run_forever(self) -> None:
        while True:
            try:
                await self.check()
            except asyncio.CancelledError:
                raise
            except Exception:
                pass   # un controllo fallito non deve mai fermare il motore
            await asyncio.sleep(INTERVAL)

    async def _state(self, fresh: bool) -> dict[str, Any]:
        if self.ai is None:
            return {"state": "none"}   # avviato senza AI, per scelta: niente da segnalare
        if fresh:
            self.ai.forget_availability()
        ready = await self.ai.is_available()
        engine = self.ai.strategy(TEXT)
        return {"state": "ready" if ready else "off", "engine": engine.name if engine else "",
                "label": engine.label if engine else "", "model": self.ai.model,
                "reason": "" if ready else self.ai.why_unavailable(TEXT)}
