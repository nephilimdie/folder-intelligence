"""Prompt dei modelli: istruzioni in inglese, esempi per lingua, nessun segnaposto dimenticato."""

import re

import pytest

from folder_intelligence import i18n, prompts
from folder_intelligence.classifier import _classify_system
from folder_intelligence.documents.prompts import document_prompt, photo_prompt
from folder_intelligence.intelligence import expand_system, summary_system
from folder_intelligence.locale_repository import repository
from folder_intelligence.router import Router
from folder_intelligence.commands import registry


def built():
    return {"router": Router(registry(), None).system_prompt(), "classify": _classify_system(),
            "expand": expand_system(), "summary": summary_system(), "photo": photo_prompt(),
            "document": document_prompt("TOTALE 6,68"), "ask": prompts.instruction("ask.system", language="x"),
            "ocr": prompts.instruction("ocr.transcribe"), "frame": prompts.instruction("vision.video_frame", language="x")}


@pytest.mark.parametrize("code", i18n.SUPPORTED)
def test_prompts_are_complete_in_every_language(code):
    i18n.set_language(code)
    for name, text in built().items():
        assert not re.search(r"\$[a-z_]+", text), (name, re.findall(r"\$[a-z_]+", text))
        assert i18n.language_name(code) in text or name in ("expand", "ocr", "router") or "x" in text, name


def test_router_examples_come_from_every_language():
    for code in i18n.SUPPORTED:
        assert repository.examples(code).get("router"), code
    text = Router(registry(), None).system_prompt()
    assert "nuova ricerca: bollette" in text and "and the passport?" in text
