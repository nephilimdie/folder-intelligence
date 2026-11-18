"""Prompt dei modelli: istruzioni in inglese in `locales/prompts/instructions.yaml` (i modelli locali le
seguono meglio), esempi per lingua in `locales/prompts/examples/<lingua>.yaml` (uniti tra le lingue).

    prompts.instruction("summary.system", language="italiano", categories="…", fields="…")
    prompts.examples("router")     # esempi di tutte le lingue
"""

from __future__ import annotations

from string import Template

from .locale_repository import repository


def instruction(key: str, **values: object) -> str:
    """Istruzione con i segnaposto $nome sostituiti. KeyError se la chiave non esiste."""
    text = repository.instructions()[key]
    return Template(str(text)).safe_substitute({k: str(v) for k, v in values.items()})


def examples(key: str) -> list[str]:
    from .i18n import SUPPORTED

    out: list[str] = []
    for code in SUPPORTED:
        out += [e for e in repository.examples(code).get(key) or [] if e not in out]
    return out
