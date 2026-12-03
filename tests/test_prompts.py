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


def test_summaries_are_written_in_english_and_found_in_italian(tmp_path):
    import asyncio

    from folder_intelligence import i18n
    from folder_intelligence.index import Index
    from folder_intelligence.intelligence import DocumentIntelligence, summary_system

    i18n.set_language("it")
    assert "English" in summary_system() and "italiano" not in summary_system().lower()

    class FakeAI:
        model = "fake"

        async def is_available(self):
            return True

        async def can_see(self):
            return False

        async def can_embed(self):
            return True

        async def embed(self, texts):   # richiesta e documento lontani per significato: conta solo il testo
            return [[0.0, 1.0] if "bolletta" in t else [1.0, 0.0] for t in texts]

        async def generate_json(self, prompt, system="", schema=None, model=None):
            if "Expand" in system:
                return {"keywords": ["bolletta", "luce", "electricity", "bill", "power"]}
            return {"category": "documenti", "title": "Electricity bill", "description": "Power bill, March",
                    "tags": ["electricity", "bill"]}

    doc = tmp_path / "scan_0042.pdf.txt"
    doc.write_text("Enel 0042 importo 85")      # nel testo nessuna parola cercata
    di = DocumentIntelligence(FakeAI(), index=Index(), use_vision=False)
    asyncio.run(di.analyze_many([doc], deep=True))
    assert di.index.get(doc)["title"] == "Electricity bill"
    hits = asyncio.run(di.search("bolletta della luce", root=tmp_path))
    assert any(str(doc) in str(h) for h in hits)
