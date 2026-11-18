"""Cosa sa il modello della conversazione quando interpreta una frase.

Senza contesto "un documento che sia recente?" sembra una ricerca nuova; con la ricerca attiva
(cosa cerchi, cosa è uscito) il modello capisce che è un seguito. Tutto resta sul Mac: il contesto
va solo al modello locale.
"""

from __future__ import annotations

from typing import Any

TOP_RESULTS = 5
LAST_REPLY_CHARS = 400


def _active_search(ctx: Any) -> list[str]:
    rs = getattr(ctx, "last_results", None)
    if rs is None:
        return ["Active search: none."]
    visible = rs.visible()
    lines = [f"Active search (results box the user is working on): «{rs.query}» — {len(visible)} of "
             f"{len(rs.hits)} files shown" + (f", filters: {rs.filters.describe()}" if rs.filters.describe() else "")]
    lines += [f"  - {h.title} ({h.name}, {h.when.strftime('%Y-%m-%d')})" for h in visible[:TOP_RESULTS]]
    return lines


def _other_boxes(ctx: Any) -> list[str]:
    active = getattr(ctx, "last_results", None)
    others = [rs.query for rs in getattr(ctx, "shared", {}).get("result_sets", []) if rs is not active]
    return [f"Other result boxes: {', '.join('«' + q + '»' for q in others[-4:])}"] if others else []


def _exchange(ctx: Any) -> list[str]:
    history = getattr(ctx, "history", [])
    users = [m["content"][:160] for m in history if m.get("role") == "user"][-3:]
    replies = [m["content"] for m in history if m.get("role") == "assistant"]
    lines = ["Previous requests: " + " | ".join(users)] if users else []
    if replies:
        lines.append("Last answer of the assistant: " + replies[-1][:LAST_REPLY_CHARS].replace("\n", " "))
    return lines


def conversation_context(ctx: Any) -> str:
    """Righe di contesto per il router AI (in inglese, come il resto del prompt)."""
    if ctx is None:
        return ""
    from datetime import datetime

    now = datetime.now()
    lines = [f"Today is {now.strftime('%A %Y-%m-%d')}, time {now.strftime('%H:%M')} (use it for relative dates).",
             f"Current folder: {getattr(ctx, 'directory', '')}"]
    try:
        lines.append(f"Documents already indexed in the current folder: "
                     f"{ctx.intelligence.index.stats(ctx.directory)['documents']}")
    except Exception:
        pass
    lines += _active_search(ctx) + _other_boxes(ctx)
    pending = getattr(ctx, "pending", None)
    if pending is not None:
        lines.append(f"Waiting for a yes/no answer about: {getattr(pending, 'description', '') or pending}")
    try:
        from . import settings

        owner = settings.load().owner_name
        if owner:
            lines.append(f"The user is {owner}: their name is in most of their documents, never use it as a "
                         "search term.")
    except Exception:
        pass
    return "\n".join(lines + _exchange(ctx))
