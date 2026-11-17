"""Rinomina intelligente: nomi dal contenuto, solo i nomi criptici, anteprima, conferma, annulla."""

import asyncio

from folder_intelligence.assistant import Assistant
from folder_intelligence.index import Index
from folder_intelligence.memory import create_memory
from folder_intelligence.renaming import NameBuilder, RenamePlanner, SkipReason, is_cryptic


def test_cryptic_names():
    for name in ("IMG_1234", "DOC_1988430403", "BSSSFN85E20Z107W", "scan0001", "document (3)", "01-2024_3",
                 "ChatGPT Image 21 mar 2026, 23_39_29", "WhatsApp Image 2025-01-02 at 10.11.12"):
        assert is_cryptic(name), name
    for name in ("Contratto affitto", "Jewelerytree", "bolletta enel gennaio"):
        assert not is_cryptic(name), name


def test_names_come_from_the_understood_content():
    b = NameBuilder()
    doc = {"name": "DOC_1988430403.pdf", "title": "Bolletta luce gennaio", "engine": "pdf+ai",
           "metadata": {"fields": {"kind": "bill", "date": "2025-02-05", "issuer": "Enel Energia", "amount": 87.4}}}
    assert b.build(doc) == "2025-02-05 Bolletta luce gennaio Enel Energia.pdf"
    no_title = {**doc, "title": "DOC_1988430403"}  # passo veloce: il titolo è il vecchio nome
    assert b.build(no_title) == "2025-02-05 Bolletta Enel Energia.pdf"
    # foto con sole etichette di scena: nessun nome ("Art", "Adulto" sarebbero peggio dell'originale)
    photo = {"name": "IMG_20250630_155853.png", "title": "IMG_20250630_155853", "mtime": 1723600000,
             "engine": "image", "metadata": {"photo": {"labels": ["art"], "people": 1}}}
    assert b.build(photo) is None
    shot = {"name": "IMG_20250630_155853.png", "title": "Ricevuta parcheggio aeroporto", "engine": "image+ai",
            "metadata": {"date": "2025-07-04"}}
    assert b.build(shot) == "2025-06-30 Ricevuta parcheggio aeroporto.png"  # data dal nome del file
    assert b.build({"name": "scan.pdf", "title": "scan", "engine": "pdf", "metadata": {}}) is None  # non letto


def test_rename_flow_with_preview_confirm_and_undo(tmp_path):
    for name, text in (("DOC_1988430403.txt", "Enel Energia bolletta luce gennaio 2025 totale 87,40 euro"),
                       ("Contratto affitto.txt", "contratto di locazione")):
        (tmp_path / name).write_text(text)
    a = Assistant(tmp_path, memory=create_memory("inmemory"), use_ai=False)

    async def flow():
        await a.handle("indicizza la cartella")
        index = a.intelligence.index
        doc = index.get(tmp_path / "DOC_1988430403.txt")
        doc.update(title="Bolletta luce gennaio", engine="text+ai",
                   metadata={**doc["metadata"], "fields": {"kind": "bill", "date": "2025-02-05", "issuer": "Enel"}})
        index.upsert(doc)
        out = await a.handle("rinomina i file con nomi strani")
        assert "DOC_1988430403.txt" in out and "→ 2025-02-05 Bolletta luce gennaio Enel.txt" in out
        assert "SOLO questi 1 file" in out and "(sì/no)" in out
        assert [h.title for h in a.last_results.hits] == ["→ 2025-02-05 Bolletta luce gennaio Enel.txt"]  # box
        assert "Contratto affitto" not in out  # nome già chiaro: non si tocca
        assert (tmp_path / "DOC_1988430403.txt").exists()  # niente prima del sì
        out = await a.handle("sì")
        assert "rinominato" in out
        renamed = [p.name for p in tmp_path.iterdir() if p.name.startswith("2025-02-05")]
        assert renamed and index.get(tmp_path / renamed[0]) is not None  # l'indice segue il nome nuovo
        await a.handle("annulla l'ultima operazione")
        assert (tmp_path / "DOC_1988430403.txt").exists()

    asyncio.run(flow())


def test_unread_files_are_not_renamed(tmp_path):
    (tmp_path / "IMG_1234.txt").write_text("x")
    plan, skipped = RenamePlanner(Index(tmp_path / "i.enc")).plan([tmp_path / "IMG_1234.txt"])
    assert not plan.moves and skipped[0].reason is SkipReason.NOT_UNDERSTOOD


def test_preview_says_what_is_not_touched(tmp_path):
    from folder_intelligence.commands.rename_files import _untouched
    from folder_intelligence.renaming import NameProposal, SkipReason

    skipped = [NameProposal(tmp_path / "IMG_1.jpg", None, SkipReason.NOT_UNDERSTOOD),
               NameProposal(tmp_path / "IMG_2.jpg", None, SkipReason.NOT_ENOUGH),
               NameProposal(tmp_path / "Contratto.pdf", None, SkipReason.CLEAR_NAME)]
    text = "".join(_untouched(skipped))
    assert "Non tocco altri 1 file" in text and "so troppo poco" in text and "Contratto" not in text
