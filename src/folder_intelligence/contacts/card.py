"""Un contatto della rubrica con i dati che servono a riordinarla (DTO): nome, telefoni, email."""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from .contact import normalize_name


@dataclass(frozen=True)
class Card:
    id: str
    given: str = ""
    family: str = ""
    nickname: str = ""
    org: str = ""
    phones: tuple[str, ...] = field(default_factory=tuple)
    emails: tuple[str, ...] = field(default_factory=tuple)
    has_image: bool = False

    @property
    def person_name(self) -> str:
        return " ".join(p for p in (self.given.strip(), self.family.strip()) if p)

    @property
    def name(self) -> str:
        """Come lo mostra Contatti: nome e cognome, o il soprannome, o l'azienda."""
        return self.person_name or self.nickname.strip() or self.org.strip()

    @property
    def name_key(self) -> str:
        """"Rossi Mario" e "mario rossi" danno la stessa chiave (parole in ordine alfabetico)."""
        return " ".join(sorted(normalize_name(self.person_name).split()))

    @property
    def is_empty(self) -> bool:
        return not self.name and not self.phones and not self.emails

    @property
    def label(self) -> str:
        """Come chiamarlo in Cronologia anche senza nome: il primo numero o la prima email."""
        return self.name or next(iter(self.phones + self.emails), "") or "—"

    @classmethod
    def from_dict(cls, d: dict) -> "Card":
        return cls(id=d["id"], given=d.get("given", ""), family=d.get("family", ""), nickname=d.get("nickname", ""),
                   org=d.get("org", ""), phones=tuple(d.get("phones", ())), emails=tuple(d.get("emails", ())),
                   has_image=bool(d.get("has_image")))

    def with_changes(self, **changes) -> "Card":
        return replace(self, **changes)

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name, "given": self.given, "family": self.family,
                "nickname": self.nickname, "org": self.org, "phones": list(self.phones),
                "emails": list(self.emails), "has_image": self.has_image}
