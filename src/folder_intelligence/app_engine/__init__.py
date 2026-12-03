"""Motore per l'app Mac: processo figlio dell'app, parla solo su standard input/output.

`folder-intelligence --app` lo avvia l'app stessa; vedi `engine_server.py` per il protocollo.
"""

from __future__ import annotations

import argparse
import asyncio
import faulthandler
import signal

from .channel import Channel
from .engine_server import EngineServer
from .job_view import JobView

__all__ = ["Channel", "EngineServer", "JobView", "run"]


def run(args: argparse.Namespace) -> int:
    channel = Channel.take_stdout()   # prima di tutto: niente stampe sul canale del protocollo
    # `kill -USR1 <pid>` scrive nel registro dell'app dove si trova il motore (se sembra fermo)
    faulthandler.register(signal.SIGUSR1, all_threads=True)
    from ..locks import IndexLock

    # un solo processo scrive l'indice cifrato: se la chat nel terminale è aperta, l'app aspetta
    IndexLock().acquire(blocking=True, on_wait=lambda: channel.event("waiting", reason="index-busy"))
    from ..assistant import Assistant
    from ..cli import build_ai
    from ..mcp_memory import McpMemory
    from ..memory import create_memory

    ai = None if args.no_ai else build_ai(args)
    assistant = Assistant(
        args.directory, memory=create_memory(args.memory), ollama=ai, use_ai=not args.no_ai,
        ai_limit=args.ai_limit, source="app", use_vision=not args.no_vision,
        index_limit=args.index_limit or None, mcp=McpMemory(args.mcp_mode),
        router_model=args.router_model, router_mode=args.router,
    )
    return asyncio.run(EngineServer(assistant, channel).serve())
