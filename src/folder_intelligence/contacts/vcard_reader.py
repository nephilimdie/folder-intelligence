"""Legge un file vCard (.vcf), il formato con cui Google Contatti, Outlook e il telefono esportano
la rubrica: i nomi (per i suggerimenti) o i contatti con telefoni ed email (per l'importazione)."""

from __future__ import annotations

import hashlib
import quopri
import re

from .card import Card
from .contact import Contact

_FOLD = re.compile(r"\r?\n[ \t]")
_ESCAPES = {r"\,": ",", r"\;": ";", r"\n": " ", r"\N": " ", "\\\\": "\\"}


def read_vcards(text: str, source: str) -> list[Contact]:
    """Ogni BEGIN:VCARD … END:VCARD con un nome diventa un contatto della fonte indicata."""
    out = []
    for fields in _cards(text):
        name = _name(fields)
        if name:
            uid = _first(fields, "UID") or hashlib.sha1(name.lower().encode()).hexdigest()[:16]
            out.append(Contact(name=name, id=f"vcard:{uid}", source=source))
    return out


def read_vcard_cards(text: str) -> list[Card]:
    """I contatti completi (nome, telefoni, email, azienda), per aggiungerli alla rubrica del Mac."""
    out = []
    for i, fields in enumerate(_cards(text)):
        family, given = _split_n(_first(fields, "N"))
        if not (given or family):
            given = _clean(_first(fields, "FN"))
        card = Card(id=f"import:{i}", given=given, family=family,
                    nickname=_clean(_first(fields, "NICKNAME").split(",")[0]),
                    org=_clean(_first(fields, "ORG").split(";")[0]),
                    phones=tuple(_clean(v) for v in fields.get("TEL", []) if _clean(v)),
                    emails=tuple(_clean(v) for v in fields.get("EMAIL", []) if _clean(v)))
        if not card.is_empty:
            out.append(card)
    return out


def _cards(text: str) -> list[dict[str, list[str]]]:
    return [_fields(card) for card in re.findall(r"BEGIN:VCARD(.*?)END:VCARD", _unfold(text), flags=re.S | re.I)]


def _unfold(text: str) -> str:
    text = re.sub(r"=\r?\n", "", text) if "QUOTED-PRINTABLE" in text.upper() else text   # a capo "morbidi" (vCard 2.1)
    return _FOLD.sub("", text)


def _fields(card: str) -> dict[str, list[str]]:
    fields: dict[str, list[str]] = {}
    for line in card.splitlines():
        head, sep, value = line.partition(":")
        if not sep:
            continue
        parts = head.split(";")
        key = parts[0].split(".")[-1].upper()          # "item1.TEL" → "TEL"
        if "QUOTED-PRINTABLE" in ";".join(parts[1:]).upper():
            value = quopri.decodestring(value.encode()).decode("utf-8", "replace")
        fields.setdefault(key, []).append(value.strip())
    return fields


def _first(fields: dict[str, list[str]], key: str) -> str:
    return (fields.get(key) or [""])[0]


def _split_n(value: str) -> tuple[str, str]:
    family, given, *_ = (value.split(";") + ["", ""])[:5]
    return _clean(family), _clean(given)


def _name(fields: dict[str, list[str]]) -> str:
    full = _clean(_first(fields, "FN"))
    if not full and _first(fields, "N"):
        family, given = _split_n(_first(fields, "N"))
        full = " ".join(p for p in (given, family) if p)
    return full or _clean(_first(fields, "NICKNAME").split(",")[0])


def _clean(value: str) -> str:
    for escaped, plain in _ESCAPES.items():
        value = value.replace(escaped, plain)
    return " ".join(value.split())
