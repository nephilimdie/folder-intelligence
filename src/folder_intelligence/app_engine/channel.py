"""Canale privato con l'app Mac: righe JSON su standard input/output del processo.

Nessuna porta e nessun indirizzo, nemmeno locale: solo il processo che ha avviato il motore
(l'app) può parlargli. Lo standard output vero è riservato al protocollo; tutto il resto che
il codice o le librerie stampano finisce sullo standard error (il registro dell'app).
"""

from __future__ import annotations

import json
import os
import sys
import threading
from typing import Any, TextIO


class Channel:
    def __init__(self, out: TextIO) -> None:
        self._out = out
        self._lock = threading.Lock()

    @classmethod
    def take_stdout(cls) -> "Channel":
        """Si tiene lo standard output per il protocollo e lo sostituisce con lo standard error:
        una `print` qualsiasi (o una libreria C) non può più rompere i messaggi."""
        sys.stdout.flush()
        private = os.dup(1)
        os.dup2(2, 1)
        sys.stdout = sys.stderr
        return cls(os.fdopen(private, "w", buffering=1, encoding="utf-8"))

    def send(self, message: dict[str, Any]) -> None:
        line = json.dumps(message, ensure_ascii=False, default=str)
        with self._lock:
            self._out.write(line + "\n")
            self._out.flush()

    def reply(self, request_id: Any, result: dict[str, Any]) -> None:
        self.send({"id": request_id, "result": result})

    def error(self, request_id: Any, message: str) -> None:
        self.send({"id": request_id, "error": {"message": message}})

    def event(self, name: str, **payload: Any) -> None:
        self.send({"event": name, **payload})
