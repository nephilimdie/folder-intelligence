"""Azioni che toccano i tuoi file o i tuoi dati (etichette, salvataggi, volti, nomi), proposte dall'AI:
prima di eseguirle la chat chiede conferma con una domanda concreta. Con il "sì" partono."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .commands.base import CommandResult
from .i18n import _

if TYPE_CHECKING:
    from .assistant import Assistant
    from .intents import Intent

CONFIRM_KEY = "_confirm"


def needs_confirmation(intent: "Intent") -> bool:
    return bool(intent.args.get(CONFIRM_KEY))


def ask(ctx: "Assistant", intent: "Intent") -> CommandResult:
    """Mette il passo in attesa del sì/no e restituisce la domanda."""
    from .assistant import PendingAction

    intent.args.pop(CONFIRM_KEY, None)
    command = ctx.registry.get(intent.type)
    what = command.preview(ctx, intent) if command else intent.type

    async def go() -> str:
        return await ctx.run_intent(intent)

    ctx.pending = PendingAction(intent.type, go, what)
    return CommandResult(_("step_confirmation.go_ahead_yes_no", what=what), {"confirm": intent.type})
