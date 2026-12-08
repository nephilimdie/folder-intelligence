"""Numeri di telefono: confrontarli anche se scritti diversamente, e completarli con il prefisso."""

from __future__ import annotations

import re

KEY_DIGITS = 9          # le ultime 9 cifre: "+39 333 1234567", "3331234567" e "0039…" coincidono
ITALY = "+39"


def digits(number: str) -> str:
    return re.sub(r"\D", "", number)


def phone_key(number: str) -> str:
    """Chiave per riconoscere lo stesso numero; "" se troppo corto per essere affidabile."""
    d = digits(number)
    return d[-KEY_DIGITS:] if len(d) >= 7 else ""


def with_prefix(number: str) -> str | None:
    """"333 1234567" → "+39 333 1234567"; None se ha già un prefisso o non sembra un numero italiano."""
    text = number.strip()
    if text.startswith("+"):
        return None
    if text.startswith("00"):
        return "+" + text[2:].lstrip()
    d = digits(text)
    mobile = d.startswith("3") and len(d) in (9, 10)
    landline = d.startswith("0") and 6 <= len(d) <= 11
    return f"{ITALY} {text}" if mobile or landline else None
