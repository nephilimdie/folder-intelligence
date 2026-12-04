"""Filtri descritti a parole: "solo i pdf", "del 2024", "togli Downloads", "sopra 100 €"…"""

from __future__ import annotations

import re

from ..documents.amount import parse_amount
from .constants import TYPE_WORDS
from .filters import Filters
from .. import vocab

_CURRENCY = "|".join(re.escape(c) for c in sorted(vocab.table("common.currencies"), key=len, reverse=True))
_NUM = rf"(\d[\d.,']*)\s*(?:{_CURRENCY})?"
_ARTICLE = rf"(?:(?:{vocab.alt('refine.articles')})\s+)?"
_ABOVE = re.compile(rf"\b(?:{vocab.alt('refine.above')})\s+{_ARTICLE}(?:€\s*)?{_NUM}")
_BELOW = re.compile(rf"\b(?:{vocab.alt('refine.below')})\s+{_ARTICLE}(?:€\s*)?{_NUM}")
_BETWEEN = re.compile(rf"\b(?:{vocab.alt('refine.between')})\s+(?:€\s*)?{_NUM}\s+(?:{vocab.alt('refine.and')})\s+"
                      rf"(?:€\s*)?{_NUM}")
_SORTS = {"date": vocab.words("refine.sort_date"), "name": vocab.words("refine.sort_name"),
          "size": vocab.words("refine.sort_size"), "relevance": vocab.words("refine.sort_relevance")}
_SORT_WORDS = "|".join(w for words in _SORTS.values() for w in words)


def refine(filters: Filters, text: str) -> list[str]:
    """Aggiorna `filters`; restituisce cosa è cambiato ([] = niente di riconosciuto, ["reset"])."""
    from ..dates import query_dates
    from ..intents import normalize

    t = normalize(text)
    if re.search(rf"\b({vocab.alt('refine.reset')})\b", t):
        filters.__init__()  # type: ignore[misc]
        return ["reset"]
    changed = []
    types = [k for k, words in TYPE_WORDS.items() if any(w in t for w in words)]
    if types:
        filters.types = types
        changed.append("types")
    if _amounts(filters, t):
        changed.append("amount")
    specs = query_dates(text) if "amount" not in changed else []
    if specs:
        filters.year, filters.month = specs[0].start.year, specs[0].start.month
        changed.append("date")
    elif "amount" not in changed:
        m = re.search(rf"\b(?:{vocab.alt('refine.year_prefix')})\s+((?:19|20)\d{{2}})\b", t) \
            or re.search(r"\b((?:19|20)\d{2})\b", t)
        if m:
            filters.year, filters.month = int(m.group(1)), None
            changed.append("date")
    m = re.search(rf"\b(?:{vocab.alt('refine.exclude')})\s+(?:(?:{vocab.alt('refine.those')})\s+)?"
                  rf"(?:{vocab.alt('refine.from_folder')})?\s*([\w~/.\- ]+?)\s*$", t)
    if m and "amount" not in changed:
        filters.exclude.append(m.group(1).strip())
        changed.append("exclude")
    m = re.search(rf"\b(?:{vocab.alt('refine.only')})\s+(?:(?:{vocab.alt('refine.those')})\s+)?"
                  rf"(?:{vocab.alt('refine.only_in')})\s+([\w~/.\- ]+?)\s*$", t)
    if m and "exclude" not in changed:
        filters.only = [m.group(1).strip()]
        changed.append("only")
    from ..search_followup import modifiers

    wanted = modifiers(t)
    if "expensive" in wanted or "cheap" in wanted:   # "la più cara", "la più economica": per importo
        filters.sort = "amount" if "expensive" in wanted else "amount_asc"
        changed.append("sort")
    elif wanted:  # "che sia recente", "il più vecchio": per data, nel verso giusto
        filters.sort = "date" if "recent" in wanted else "date_asc"
        changed.append("sort")
    m = re.search(rf"\b(?:{vocab.alt('refine.sort')})\b.*\b({_SORT_WORDS})", t)
    if m and not wanted:
        filters.sort = _sort_key(m.group(1))
        changed.append("sort")
    return changed


def _amounts(filters: Filters, t: str) -> bool:
    m = _BETWEEN.search(t)
    if m:
        filters.min_amount, filters.max_amount = parse_amount(m.group(1))[0], parse_amount(m.group(2))[0]
        return True
    above, below = _ABOVE.search(t), _BELOW.search(t)
    if above:
        filters.min_amount = parse_amount(above.group(1))[0]
    if below:
        filters.max_amount = parse_amount(below.group(1))[0]
    return bool(above or below)


def _sort_key(word: str) -> str:
    return next((key for key, words in _SORTS.items() if word in words), "relevance")
