"""Istruzioni per il router AI (testo in locales/prompts/: istruzioni in inglese, esempi per lingua)."""

from __future__ import annotations

from . import prompts
from .i18n import language_name


def system_prompt(catalog: str, max_steps: int) -> str:
    return prompts.instruction("router.system", catalog=catalog, max_steps=max_steps, language=language_name(),
                               examples="\n".join(prompts.examples("router")))
