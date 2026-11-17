"""Piano di rinomina: ogni file resta nella sua cartella, cambia solo il nome. Passa dalla stessa
strada di "organizza" (conferma, ricontrollo, registro, "annulla l'ultima operazione")."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from ..organizer import Move, Plan, unique_destination
from .cryptic_name import is_cryptic
from .name_builder import NameBuilder, understood
from .name_proposal import NameProposal
from .skip_reason import SkipReason

if TYPE_CHECKING:
    from ..index import Index

MAX_FILES = 200


class RenamePlanner:
    def __init__(self, index: "Index", builder: NameBuilder | None = None) -> None:
        self.index = index
        self.builder = builder or NameBuilder()

    def propose(self, path: Path, only_cryptic: bool) -> NameProposal:
        if only_cryptic and not is_cryptic(path.stem):
            return NameProposal(path, None, SkipReason.CLEAR_NAME)
        doc = self.index.get(path)
        if not doc or not understood(doc):
            return NameProposal(path, None, SkipReason.NOT_UNDERSTOOD)
        new = self.builder.build(doc)
        if new is None:
            return NameProposal(path, None, SkipReason.NOT_ENOUGH)
        if new.lower() == path.name.lower():
            return NameProposal(path, None, SkipReason.SAME_NAME)
        return NameProposal(path, new)

    def plan(self, paths: list[Path], only_cryptic: bool = True) -> tuple[Plan, list[NameProposal]]:
        """(piano con i file da rinominare, proposte saltate con il motivo)."""
        plan = Plan(kind="rename", root=str(paths[0].parent) if paths else "")
        skipped, reserved = [], set()
        for path in paths[:MAX_FILES]:
            proposal = self.propose(path, only_cryptic)
            if proposal.new_name is None:
                skipped.append(proposal)
                continue
            dst = unique_destination(path.with_name(proposal.new_name), reserved)
            reserved.add(dst)
            plan.moves.append(Move(str(path), str(dst), "rename"))
        return plan, skipped
