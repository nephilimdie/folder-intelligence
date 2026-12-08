"""Una correzione proposta per un contatto (DTO): com'è, come diventerebbe (None = da eliminare)."""

from __future__ import annotations

from dataclasses import dataclass

from ..card import Card


@dataclass(frozen=True)
class CardFix:
    kind: str              # la regola: "empty", "no_name", "caps", "spaces", "prefix"
    before: Card
    after: Card | None     # None: il contatto si elimina

    def to_dict(self) -> dict:
        return {"kind": self.kind, "id": self.before.id, "before": self.before.to_dict(),
                "after": self.after.to_dict() if self.after else None}
