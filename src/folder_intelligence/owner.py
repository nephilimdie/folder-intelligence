"""Chi usa l'app: "mi chiamo Stefano Bassetto" è un'informazione su di te, non qualcosa da cercare.

Il nome si salva nelle impostazioni (cifrate). Nelle ricerche il tuo nome non fa da filtro: compare
in quasi tutti i tuoi documenti e allargherebbe i risultati a tutto l'archivio.
"""

from __future__ import annotations

import re
from . import vocab

_INTRO = re.compile(rf"\s*[,;.]?\s*\b(?:{vocab.alt('owner.intro')})\s+"
                    r"([^\W\d_][\w'’ -]{1,60}?)\s*(?=[,.;!?]|$)", re.I)


def split_intro(text: str) -> tuple[str, str | None]:
    """(frase senza la presentazione, nome) — nome None se non ti sei presentato."""
    m = _INTRO.search(text)
    if not m:
        return text, None
    rest = (text[: m.start()] + text[m.end():]).strip(" ,;")
    return rest or text, " ".join(w.capitalize() for w in m.group(1).split())


def name() -> str:
    """Chi usa l'app: il nome detto in chat ("mi chiamo …") o, se manca, quello dell'utente macOS."""
    from . import settings

    saved = settings.load().owner_name
    if saved:
        return saved
    try:
        import os
        import pwd

        return pwd.getpwuid(os.getuid()).pw_gecos.split(",")[0].strip()
    except (KeyError, ImportError):
        return ""


def remember(name: str) -> None:
    from . import settings

    if name and name != settings.load().owner_name:
        settings.update(owner_name=name)


def without_owner(query: str) -> str:
    """La richiesta senza il tuo nome e cognome (se resta qualcos'altro da cercare)."""
    from . import settings

    names = {w.lower() for w in settings.load().owner_name.split() if len(w) > 2}
    if not names:
        return query
    kept = [w for w in query.split() if w.lower().strip(",.;") not in names]
    return " ".join(kept) if kept else query
