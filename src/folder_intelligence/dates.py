"""Date nel linguaggio naturale (italiano e inglese).

- `query_dates(text)`: date citate in una ricerca ("31/03/2024", "marzo 2024", "03-2024",
  "March 2024") → intervallo + frasi da cercare nel testo/nome dei documenti;
- `parse_due(text)`: scadenza di un promemoria ("domani", "venerdì", "il 20 novembre",
  "tra 3 giorni", "on Nov 20") → (data, testo senza la data).
"""

from __future__ import annotations

import calendar
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from . import vocab

MONTHS = vocab.table("dates.months")            # nomi e abbreviazioni dei mesi di ogni lingua → numero
WEEKDAYS = vocab.table("dates.weekdays")        # giorni della settimana → 0 (lunedì) … 6


def _by_length(words) -> str:
    """Alternativa con le voci più lunghe prima ("dopodomani" prima di "domani")."""
    return "|".join(sorted(words, key=len, reverse=True))


_MONTH_RE = _by_length(MONTHS)


def _norm(text: str) -> str:
    t = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in t if not unicodedata.combining(c))


@dataclass
class DateSpec:
    start: date
    end: date
    kind: str                                   # "day" | "month"
    phrases: list[str] = field(default_factory=list)   # da cercare come frase nel testo (FTS)
    name_patterns: list[str] = field(default_factory=list)  # da cercare nel nome del file
    matched: str = ""                           # il pezzo di frase riconosciuto


def _month_names(m: int) -> list[str]:
    """Il nome completo del mese in ogni lingua ("marzo", "march")."""
    from .i18n import SUPPORTED

    names = (vocab.in_language("dates.month_names", code) or [] for code in SUPPORTED)
    return list(dict.fromkeys(n[m] for n in names if len(n) > m and n[m]))


def _day(y: int, m: int, d: int, matched: str) -> DateSpec | None:
    try:
        dt = date(y, m, d)
    except ValueError:
        return None
    dd, mm = f"{d:02d}", f"{m:02d}"
    return DateSpec(dt, dt, "day", matched=matched,
                    phrases=[f"{dd} {mm} {y}", f"{y} {mm} {dd}",
                             *(p for name in _month_names(m) for p in (f"{d} {name} {y}", f"{name} {d} {y}"))],
                    name_patterns=[f"{dd}-{mm}-{y}", f"{y}-{mm}-{dd}", f"{y}{mm}{dd}", f"{dd}{mm}{y}",
                                   f"{y}.{mm}.{dd}", f"{dd}.{mm}.{y}", f"{dd}_{mm}_{y}", f"{y}_{mm}_{dd}"])


def _month(y: int, m: int, matched: str) -> DateSpec | None:
    if not 1 <= m <= 12:
        return None
    mm = f"{m:02d}"
    last = calendar.monthrange(y, m)[1]
    return DateSpec(date(y, m, 1), date(y, m, last), "month", matched=matched,
                    phrases=[f"{mm} {y}", f"{y} {mm}", *(f"{name} {y}" for name in _month_names(m))],
                    name_patterns=[f"{mm}-{y}", f"{y}-{mm}", f"{mm}_{y}", f"{y}_{mm}", f"{y}{mm}",
                                   *(p for name in _month_names(m) for p in (f"{name}_{y}", f"{name} {y}"))])


def query_dates(text: str) -> list[DateSpec]:
    """Date esplicite in una richiesta di ricerca (giorno o mese+anno)."""
    t = _norm(text)
    found: list[DateSpec] = []
    taken: list[tuple[int, int]] = []

    def free(m: re.Match) -> bool:
        return not any(a < m.end() and m.start() < b for a, b in taken)

    patterns = [
        # 31/03/2024 · 31-03-2024 · 31.03.2024
        (r"\b(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})\b", lambda m: _day(int(m[3]), int(m[2]), int(m[1]), m[0])),
        # 2024-03-31
        (r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", lambda m: _day(int(m[1]), int(m[2]), int(m[3]), m[0])),
        # 31 marzo 2024 · 31 march 2024
        (rf"\b(\d{{1,2}})\s+({_MONTH_RE})\.?\s+(\d{{4}})\b", lambda m: _day(int(m[3]), MONTHS[m[2]], int(m[1]), m[0])),
        # march 31, 2024
        (rf"\b({_MONTH_RE})\.?\s+(\d{{1,2}}),?\s+(\d{{4}})\b", lambda m: _day(int(m[3]), MONTHS[m[1]], int(m[2]), m[0])),
        # marzo 2024 · march 2024
        (rf"\b({_MONTH_RE})\.?\s+(?:(?:{vocab.alt('dates.of')})\s+)?(\d{{4}})\b", lambda m: _month(int(m[2]), MONTHS[m[1]], m[0])),
        # 03/2024 · 03-2024 · 2024-03
        (r"\b(\d{1,2})[/\-](\d{4})\b", lambda m: _month(int(m[2]), int(m[1]), m[0])),
        (r"\b(\d{4})[/\-](\d{1,2})\b", lambda m: _month(int(m[1]), int(m[2]), m[0])),
    ]
    for pattern, build in patterns:
        for m in re.finditer(pattern, t):
            if not free(m):
                continue
            spec = build(m)
            if spec is not None:
                found.append(spec)
                taken.append((m.start(), m.end()))
    return found


def strip_dates(text: str, specs: list[DateSpec]) -> str:
    t = _norm(text)
    for s in specs:
        t = t.replace(s.matched, " ")
    return re.sub(r"\s+", " ", t).strip()


# --------------------------------------------------------------------- scadenze
_RELATIVE = vocab.table("dates.relative")       # oggi 0, domani 1, ieri -1…


def parse_due(text: str, today: date | None = None) -> tuple[date | None, str]:
    """('ricordami di pagare l'affitto venerdì') → (data del prossimo venerdì, 'pagare l'affitto').

    Restituisce (None, testo) se non c'è nessuna data."""
    today = today or date.today()
    original = text
    t = _norm(text)

    def cut(m: re.Match) -> str:
        # rimuove la data dal testo originale (stesse posizioni: _norm non cambia le lunghezze
        # per i caratteri latini comuni) e le preposizioni rimaste ("entro", "il", "on", "by")
        s = original[: m.start()] + original[m.end():]
        s = re.sub(rf"\s+({vocab.alt('dates.trailing_words')})\s*$", "", s.strip(), flags=re.I)
        s = re.sub(rf"^\s*({vocab.alt('dates.leading_words')})\s+", "", s, flags=re.I)
        return re.sub(r"\s{2,}", " ", s).strip(" ,.")

    m = re.search(rf"\b({_by_length(_RELATIVE)})\b", t)
    if m:
        return today + timedelta(days=_RELATIVE[m[1]]), cut(m)
    weeks = vocab.words("dates.weeks")
    m = re.search(rf"\b(?:{vocab.alt('dates.in')})\s+(\d{{1,3}})\s+({_by_length(vocab.words('dates.days') + weeks)})\b", t)
    if m:
        n = int(m[1]) * (7 if m[2] in weeks else 1)
        return today + timedelta(days=n), cut(m)
    m = re.search(rf"\b(?:(?:{vocab.alt('dates.weekday_prefix')})\s+)?({_by_length(WEEKDAYS)})\b", t)
    if m:
        delta = (WEEKDAYS[m[1]] - today.weekday()) % 7 or 7
        return today + timedelta(days=delta), cut(m)
    specs = [s for s in query_dates(text) if s.kind == "day"]
    if specs:
        mm = re.search(re.escape(specs[0].matched), t)
        return specs[0].start, cut(mm) if mm else text
    # "il 20 novembre" / "20 nov" / "nov 20" senza anno → prossima occorrenza
    m = re.search(rf"\b(\d{{1,2}})\s+({_MONTH_RE})\b|\b({_MONTH_RE})\.?\s+(\d{{1,2}})\b", t)
    if m:
        day, month = (int(m[1]), MONTHS[m[2]]) if m[1] else (int(m[4]), MONTHS[m[3]])
        for year in (today.year, today.year + 1):
            try:
                d = date(year, month, day)
            except ValueError:
                break
            if d >= today:
                return d, cut(m)
    m = re.search(r"\b(\d{1,2})[/.](\d{1,2})\b(?![/.]\d)", t)  # 20/11 senza anno
    if m:
        for year in (today.year, today.year + 1):
            try:
                d = date(year, int(m[2]), int(m[1]))
            except ValueError:
                break
            if d >= today:
                return d, cut(m)
    return None, original.strip()


# --------------------------------------------------------------------- orari
_TIME_RE = re.compile(
    rf"\b(?:{vocab.alt('dates.time_prefix')})\s+(\d{{1,2}})(?:[:.](\d{{2}}))?\s*(am|pm|a\.m\.|p\.m\.)?(?!\s*(?:/|-|\d))"
    r"|\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", re.I)


def parse_time(text: str) -> tuple[time | None, str]:
    """'chiamare il notaio alle 15:30' → (15:30, 'chiamare il notaio'); 'at 3pm' → 15:00."""
    m = _TIME_RE.search(text)
    if not m:
        return None, text
    hour = int(m[1] or m[4])
    minute = int(m[2] or m[5] or 0)
    ampm = (m[3] or m[6] or "").lower().replace(".", "")
    if ampm == "pm" and hour < 12:
        hour += 12
    if ampm == "am" and hour == 12:
        hour = 0
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None, text
    rest = (text[: m.start()] + text[m.end():]).strip()
    return time(hour, minute), re.sub(r"\s{2,}", " ", rest).strip(" ,.")


DEFAULT_DUE_HOURS = 6


_PART_HOURS = vocab.table("dates.parts_of_day")   # mattina 9, pomeriggio 15, sera 20…
_PART_OF_DAY = re.compile(rf"\b(?:(?:{vocab.alt('dates.part_prefix')})\s+)?({_by_length(_PART_HOURS)})\b", re.I)


def parse_when(text: str, now: datetime | None = None,
               default_hours: float | None = DEFAULT_DUE_HOURS) -> tuple[date | datetime | None, str]:
    """Data e ora di un promemoria.

    - "domani alle 9" → datetime; "venerdì" → date; "alle 15" → oggi alle 15 (o domani se già passato);
    - nessuna data: `now + default_hours` (None per non mettere una scadenza)."""
    now = now or datetime.now()
    part = _PART_OF_DAY.search(text)   # "domani mattina": parola tolta dal testo, ora di default se manca
    if part:
        text = (text[: part.start()] + text[part.end():]).strip()
    at, rest = parse_time(text)
    if at is None and part:
        at = time(_PART_HOURS[part.group(1).lower()], 0)
    day, rest = parse_due(rest, now.date())
    rest = re.sub(r"\s{2,}", " ", rest).strip()
    if day is not None and at is not None:
        return datetime.combine(day, at), rest
    if day is not None:
        return day, rest
    if at is not None:
        when = datetime.combine(now.date(), at)
        return (when if when > now else when + timedelta(days=1)), rest
    if default_hours:
        return (now + timedelta(hours=default_hours)).replace(second=0, microsecond=0), rest
    return None, rest
