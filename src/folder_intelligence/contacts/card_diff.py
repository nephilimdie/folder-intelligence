"""Cosa è cambiato in un contatto (DTO), campo per campo, per la Cronologia: nome A → B, numero
aggiunto o tolto, foto, contatto creato o eliminato."""

from __future__ import annotations

from dataclasses import dataclass

from .card import Card
from .phone import phone_key


@dataclass(frozen=True)
class CardDiff:
    before: Card | None      # None: il contatto è nuovo
    after: Card | None       # None: il contatto è eliminato
    merged_into: str = ""    # eliminato perché unito a questo contatto

    def changes(self) -> list[dict[str, str]]:
        if self.before is None:
            return [{"field": "contact", "op": "created"}]
        if self.after is None:
            return [{"field": "contact", "op": "merged", "new": self.merged_into} if self.merged_into
                    else {"field": "contact", "op": "deleted"}]
        b, a = self.before, self.after
        out = [{"field": f, "op": "changed", "old": getattr(b, f), "new": getattr(a, f)}
               for f in ("name", "org", "nickname") if getattr(b, f) != getattr(a, f)]
        out += _list_changes("phone", b.phones, a.phones, phone_key)
        out += _list_changes("email", b.emails, a.emails, str.lower)
        if b.has_image != a.has_image:
            out.append({"field": "photo", "op": "added" if a.has_image else "removed"})
        return out

    def to_move(self) -> dict:
        """La riga della Cronologia: com'era → com'è, con i cambiamenti."""
        return {"src": self.before.label if self.before else "", "dst": self.after.label if self.after else "",
                "changes": self.changes()}


def _list_changes(field: str, old: tuple[str, ...], new: tuple[str, ...], key) -> list[dict[str, str]]:
    old_keys = {key(v) or v: v for v in old}
    new_keys = {key(v) or v: v for v in new}
    out = [{"field": field, "op": "changed", "old": old_keys[k], "new": new_keys[k]}
           for k in old_keys.keys() & new_keys.keys() if old_keys[k] != new_keys[k]]
    out += [{"field": field, "op": "added", "new": v} for k, v in new_keys.items() if k not in old_keys]
    out += [{"field": field, "op": "removed", "old": v} for k, v in old_keys.items() if k not in new_keys]
    return out
