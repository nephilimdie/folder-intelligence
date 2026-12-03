"""Intestazione di un'email salvata (.eml, .emlx di Mail): oggetto, mittente, data, prime righe."""

from __future__ import annotations

import email
import email.policy
from email.utils import parsedate_to_datetime
from pathlib import Path

EXTENSIONS = {".eml", ".emlx"}
MAX_BYTES = 256 * 1024


def read_email(path: Path) -> dict | None:
    """{"subject", "sender", "date", "first_line"} oppure None se non è un'email leggibile."""
    if path.suffix.lower() not in EXTENSIONS:
        return None
    try:
        raw = path.read_bytes()[:MAX_BYTES]
    except OSError:
        return None
    if path.suffix.lower() == ".emlx":   # la prima riga di Mail è la lunghezza del messaggio
        raw = raw.split(b"\n", 1)[-1]
    msg = email.message_from_bytes(raw, policy=email.policy.default)
    subject = str(msg.get("subject") or "").strip()
    if not subject and not msg.get("from"):
        return None
    try:
        date = parsedate_to_datetime(str(msg.get("date"))).date().isoformat() if msg.get("date") else None
    except (TypeError, ValueError):
        date = None
    return {"subject": subject, "sender": str(msg.get("from") or "").strip(), "date": date,
            "first_line": _first_line(msg)}


def _first_line(msg) -> str:
    try:
        body = msg.get_body(preferencelist=("plain",))
        text = body.get_content() if body is not None else ""
    except Exception:
        return ""
    return next((ln.strip() for ln in text.splitlines() if len(ln.strip()) > 3 and not ln.startswith(">")), "")[:200]
