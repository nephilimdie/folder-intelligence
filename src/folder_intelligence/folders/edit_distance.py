"""Distanza di Levenshtein: quante modifiche (inserire, togliere, cambiare una lettera) separano due parole."""

from __future__ import annotations


def levenshtein(a: str, b: str, limit: int = 3) -> int:
    """Distanza tra `a` e `b`; si ferma presto oltre `limit` (restituisce limit + 1)."""
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        current = [i]
        for j, cb in enumerate(b, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (ca != cb)))
        if min(current) > limit:
            return limit + 1
        previous = current
    return previous[-1]


def allowed_typos(word: str) -> int:
    """Errori tollerati: nessuno per parole cortissime, 1 fino a 6 lettere, 2 oltre."""
    return 0 if len(word) < 4 else 1 if len(word) <= 6 else 2
