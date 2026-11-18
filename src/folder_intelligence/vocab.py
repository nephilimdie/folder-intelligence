"""Vocabolario interno: le parole che i comandi riconoscono, in `locales/vocab/<lingua>.yaml`.

Si riconoscono **tutte le lingue insieme** (chi scrive mescola spesso italiano e inglese):

    vocab.words("duplicates.words")   # ("duplicat", "doppion", …, "duplicate", "dupes", …)
    vocab.alt("search.verbs")          # "cerca|trova|…|search(?: for)?|…" da mettere in una regex
    vocab.table("dates.months")        # {"gennaio": 1, …, "january": 1, …}
    vocab.groups("refine.types")       # {"pdf": ("pdf", "scansion", "scan"), …}: liste unite per voce
    vocab.in_language("dates.months_short", "it")   # valori di una sola lingua (per mostrare)

Le voci sono frammenti di espressione regolare; per aggiungere una lingua basta il suo file.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from .locale_repository import repository


def _languages() -> tuple[str, ...]:
    from .i18n import SUPPORTED

    return SUPPORTED


def _get(code: str, key: str) -> Any:
    node: Any = repository.vocab(code)
    for part in key.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def in_language(key: str, code: str) -> Any:
    """Il valore di una sola lingua (None se manca)."""
    return _get(code, key)


@lru_cache(maxsize=None)
def words(key: str) -> tuple[str, ...]:
    """Le voci di tutte le lingue, senza doppioni, nell'ordine dei file."""
    out: list[str] = []
    for code in _languages():
        for word in _get(code, key) or ():
            if word not in out:
                out.append(word)
    return tuple(out)


@lru_cache(maxsize=None)
def alt(key: str) -> str:
    """Alternativa per una regex: "a|b|c" (le voci sono già frammenti di regex).
    Senza voci: un'alternativa che non corrisponde mai (una vuota corrisponderebbe a tutto)."""
    return "|".join(words(key)) or "(?!)"


@lru_cache(maxsize=None)
def table(key: str) -> dict[str, Any]:
    """Tabelle di tutte le lingue unite (a parità di voce vale l'ultima lingua)."""
    out: dict[str, Any] = {}
    for code in _languages():
        out.update(_get(code, key) or {})
    return out


@lru_cache(maxsize=None)
def groups(key: str) -> dict[str, tuple[str, ...]]:
    """Tabelle di liste: per ogni voce, le liste di tutte le lingue unite (es. i tipi di file)."""
    out: dict[str, list[str]] = {}
    for code in _languages():
        for name, items in (_get(code, key) or {}).items():
            bucket = out.setdefault(name, [])
            bucket += [i for i in items if i not in bucket]
    return {name: tuple(items) for name, items in out.items()}
