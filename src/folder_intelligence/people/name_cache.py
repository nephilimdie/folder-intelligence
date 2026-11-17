"""Nomi delle persone conosciute, per far riconoscere ai comandi frasi come "foto di Marco".

I comandi decidono se una frase è loro senza accedere all'indice: questa cache la aggiorna
`PeopleService` quando legge o dà un nome. Solo in memoria, mai su disco.
"""

from __future__ import annotations

_known: set[str] = set()


def remember(names: list[str]) -> None:
    for name in names:
        low = name.strip().lower()
        if low:
            _known.add(low)
            _known.update(part for part in low.split() if len(part) > 2)


def forget() -> None:
    _known.clear()


def is_known(name: str) -> bool:
    return name.strip().lower() in _known
