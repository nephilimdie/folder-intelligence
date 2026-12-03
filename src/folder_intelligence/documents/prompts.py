"""Istruzioni per il modello visivo: foto (descrizione) e documenti (descrizione + campi)."""

from __future__ import annotations

from .document_fields import DocumentFields
from .. import prompts


def _language() -> str:
    return prompts.INDEX_LANGUAGE   # quello che si salva nell'indice è sempre in inglese


def photo_prompt() -> str:
    return prompts.instruction("vision.photo", language=_language())


def document_prompt(ocr_text: str) -> str:
    hint = prompts.instruction("vision.ocr_hint", text=ocr_text[:1500]) if ocr_text.strip() else ""
    return prompts.instruction("vision.document", ocr_hint=hint, language=_language(),
                               fields=DocumentFields.schema_hint())
