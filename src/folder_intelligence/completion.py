"""Autocompletamento per la chat: percorsi di cartelle e frasi di comando.

La logica è pura (nessuna dipendenza da terminale) e viene adattata sia a
prompt_toolkit sia a readline in `cli.py`; è riusata anche dall'API (/complete).
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from .i18n import _
from .intents import HOME_ALIASES
from . import vocab

def commands() -> list[str]:
    """Frasi proposte quando si scrive all'inizio della riga, nella lingua dell'app."""
    from .i18n import DEFAULT, lang

    return list(vocab.in_language("completion.phrases", lang()) or vocab.in_language("completion.phrases", DEFAULT))


# Parole dopo le quali ha senso proporre una cartella anche senza "/" iniziale.
FOLDER_TRIGGERS = set(vocab.words("completion.folder_triggers"))

MAX_RESULTS = 50


@dataclass(frozen=True)
class Completion:
    text: str            # testo che sostituisce il token
    start: int           # quanti caratteri prima del cursore vengono sostituiti (negativo)
    display: str         # cosa mostrare nel menu
    meta: str = ""       # descrizione breve (es. "cartella", "comando")


def escape_path(path: str) -> str:
    return path.replace("\\", "\\\\").replace(" ", "\\ ")


def unescape_path(path: str) -> str:
    return re.sub(r"\\(.)", r"\1", path)


def current_token(text: str) -> str:
    """Ultimo token prima del cursore; gli spazi preceduti da backslash non lo spezzano."""
    m = re.search(r"((?:\\.|[^\s\\])*)$", text)
    return m.group(1) if m else ""


def _list_dirs(base: Path, prefix: str, include_hidden: bool) -> list[str]:
    try:
        entries = sorted(os.scandir(base), key=lambda e: e.name.lower())
    except OSError:
        return []
    out: list[str] = []
    pl = prefix.lower()
    for e in entries:
        if not include_hidden and e.name.startswith(".") and not prefix.startswith("."):
            continue
        try:
            is_dir = e.is_dir()
        except OSError:
            continue
        if is_dir and e.name.lower().startswith(pl):
            out.append(e.name)
            if len(out) >= MAX_RESULTS:
                break
    return out


def complete_path(token: str, cwd: Path, home: Path | None = None) -> list[Completion]:
    """Completa `token` (es. '~/Doc', '/Us', 'sub/a', 'My\\ Fo') con le sole cartelle."""
    home = home or Path.home()
    raw = unescape_path(token)
    head, _sep, prefix = raw.rpartition("/")
    if "/" in raw:
        head_dir = head + "/" if head else "/"
    else:
        head_dir = ""

    if head_dir.startswith("~"):
        base = Path(str(home) + head_dir[1:])
    elif head_dir.startswith("/"):
        base = Path(head_dir)
    else:
        base = cwd / head_dir if head_dir else cwd

    if raw == "~":
        return [Completion("~/", -len(token), "~/", "home")]

    result = []
    for name in _list_dirs(base, prefix, include_hidden=prefix.startswith(".")):
        full = f"{head_dir}{name}/"
        result.append(Completion(escape_path(full), -len(token), name + "/", _("completion.folder")))
    return result


def folder_completions(text_before_cursor: str, cwd: Path, home: Path | None = None) -> list[Completion]:
    """Solo le cartelle: percorso scritto, dopo "in"/"cartella"…, o una parola che inizia come una
    cartella vera ("indicizza Downl"). Vuoto se nel punto del cursore non si sta scrivendo una cartella."""
    home = home or Path.home()
    token = current_token(text_before_cursor)
    before = text_before_cursor[: len(text_before_cursor) - len(token)]
    if token.startswith(("~", "/", "./", "../")) or "/" in token:
        return complete_path(token, cwd, home)
    if not before.strip():
        return []   # prima parola della riga: è un comando, non una cartella
    prev_words = re.findall(r"\w+", before.lower())
    prev = prev_words[-1] if prev_words else ""
    if prev not in FOLDER_TRIGGERS and len(token) < 2:
        return []
    out: list[Completion] = []
    tl = token.lower()
    seen: set[str] = set()
    for alias, real in HOME_ALIASES.items():   # "Scrivania" → ~/Desktop
        shown = f"~/{real}" if home == Path.home() else str(home / real)
        if real and token and alias.startswith(tl) and (home / real).is_dir() and shown not in seen:
            seen.add(shown)
            out.append(Completion(escape_path(shown), -len(token), real, shown))
    # cartelle conosciute (sorvegliate, indicizzate, standard, di lavoro): prefisso con un Trie e, dopo
    # "in"/"cartella", anche con errori di battitura (Levenshtein); le più usate prima
    from . import folders

    directory = folders.directory()
    known = (directory.suggest(token, cwd) if prev in FOLDER_TRIGGERS else directory.starting_with(token, cwd)) \
        if token else []
    for f in known:
        if f.display not in seen:
            seen.add(f.display)
            out.append(Completion(escape_path(f.display), -len(token), f.name, f.display))
    if prev in FOLDER_TRIGGERS:
        out += [c for c in complete_path(token, cwd, home) if c.meta not in seen]
    return out[:MAX_RESULTS]


def complete(text_before_cursor: str, cwd: Path, home: Path | None = None) -> list[Completion]:
    """Completamenti per la riga corrente: prima le cartelle, poi le frasi di comando."""
    folders = folder_completions(text_before_cursor, cwd, home)
    if folders:
        return folders
    token = current_token(text_before_cursor)
    before = text_before_cursor[: len(text_before_cursor) - len(token)]

    # inizio riga → frasi di comando
    if not before.strip():
        low = text_before_cursor.lower()
        return [Completion(c, -len(text_before_cursor), c.strip(), _("completion.command"))
                for c in commands() if c.startswith(low) and c != low]

    # altrove: le frasi intere che iniziano come la riga scritta
    low = text_before_cursor.lower()
    return [Completion(c, -len(text_before_cursor), c.strip(), _("completion.command"))
            for c in commands() if c.startswith(low) and c != low]


def prompt_toolkit_completer(get_cwd):
    """Adattatore prompt_toolkit (usato da chat classica e interfaccia a pannelli)."""
    from prompt_toolkit.completion import Completer
    from prompt_toolkit.completion import Completion as PTCompletion

    class _Completer(Completer):
        def get_completions(self, document, complete_event):
            for c in complete(document.text_before_cursor, get_cwd()):
                yield PTCompletion(c.text, start_position=c.start, display=c.display, display_meta=c.meta)

    return _Completer()
