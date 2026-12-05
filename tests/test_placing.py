"""Dove mettere un file arrivato: cartelle con file simili, la scelta dell'AI, lo spostamento annullabile."""

import asyncio
from pathlib import Path

from folder_intelligence.index import Index
from folder_intelligence.placing import NeighborFolders, PlacementAdvisor


def _home(tmp_path: Path) -> tuple[Path, Index]:
    home = tmp_path / "home"
    index = Index(tmp_path / "i.db.enc")
    for rel, text in (("Documents/Clienti/Rossi/f24_rossi_2024.pdf", "F24 Rossi Mario versamento"),
                      ("Documents/Clienti/Rossi/fattura_rossi.pdf", "Fattura Rossi Mario"),
                      ("Documents/Ricette/torta.txt", "Torta di mele"),
                      ("Downloads/f24_rossi_vecchio.pdf", "F24 Rossi Mario"),
                      ("Library/Caches/f24_rossi.pdf", "F24 Rossi Mario")):
        path = home / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        index.upsert({"path": str(path), "name": path.name, "ext": path.suffix, "size": 1, "mtime": 0.0,
                      "category": "documenti", "title": path.stem, "description": text, "text": text})
    (home / "Pictures").mkdir()
    new = home / "Downloads" / "F24_Rossi_marzo.pdf"
    new.write_text("F24 Rossi Mario marzo")
    index.upsert({"path": str(new), "name": new.name, "ext": ".pdf", "size": 1, "mtime": 0.0,
                  "category": "documenti", "title": new.stem, "description": "F24 Rossi Mario", "text": ""})
    return home, index


def test_similar_files_point_to_their_folder_not_to_inboxes_or_the_library(tmp_path):
    home, index = _home(tmp_path)
    found = NeighborFolders(index, home).find(index.get(home / "Downloads" / "F24_Rossi_marzo.pdf"))
    assert found[0][0] == home / "Documents/Clienti/Rossi" and found[0][2] == 2
    assert all("Library" not in str(f) and f.name != "Downloads" for f, *_ in found)


def test_without_ai_the_similar_folder_comes_first_then_the_standard_one(tmp_path):
    home, index = _home(tmp_path)
    doc = index.get(home / "Downloads" / "F24_Rossi_marzo.pdf")
    choices = asyncio.run(PlacementAdvisor(None, index, home).suggest(doc))
    assert choices[0].display == "~/Documents/Clienti/Rossi" and choices[0].similar == 2
    assert any(c.folder == str(home / "Documents") for c in choices)


def test_ai_picks_a_candidate_or_a_new_subfolder_never_outside(tmp_path):
    home, index = _home(tmp_path)

    class FakeAI:
        async def generate_json(self, prompt, system="", schema=None, model=None):
            assert "~/Documents/Clienti/Rossi" in prompt
            return {"choices": [{"folder": "~/Documents/Clienti/Rossi/2025", "reason": "F24 di Rossi"},
                                {"folder": "~/../etc", "reason": "no"},
                                {"folder": "~/Documents/Clienti/Rossi", "reason": "pratiche Rossi"}]}

    doc = index.get(home / "Downloads" / "F24_Rossi_marzo.pdf")
    choices = asyncio.run(PlacementAdvisor(FakeAI(), index, home).suggest(doc))
    assert (choices[0].display, choices[0].new) == ("~/Documents/Clienti/Rossi/2025", True)
    assert choices[1].reason == "pratiche Rossi" and "etc" not in " ".join(c.folder for c in choices)


def test_moving_the_file_goes_to_history_and_undoes(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from folder_intelligence.app_engine.organize_methods import OrganizeMethods
    from folder_intelligence.app_engine.place_methods import PlaceMethods
    from folder_intelligence.assistant import Assistant
    from folder_intelligence.memory import create_memory

    root = tmp_path / "Downloads"
    root.mkdir()
    (root / "nota.txt").write_text("x")
    server = SimpleNamespace(assistant=Assistant(root, memory=create_memory("inmemory"), use_ai=False))
    place, organize = PlaceMethods(server), OrganizeMethods(server)

    async def flow():
        done = await place.apply({"path": str(root / "nota.txt"), "folder": str(tmp_path / "Note" / "2025")})
        assert Path(done["path"]).exists() and not (root / "nota.txt").exists()
        op = (await organize.history({}))["operations"][0]
        assert op["kind"] == "place" and op["label"]
        await organize.undo({"id": done["operation"]})
        assert (root / "nota.txt").exists()

    asyncio.run(flow())


def test_front_and_back_of_a_document_are_companions(tmp_path):
    from folder_intelligence.placing import CompanionFiles

    for name in ("CI_Stefano_fronte.jpeg", "CI_Stefano_retro.jpeg", "CI_Gianni_fronte.png", "fattura.pdf"):
        (tmp_path / name).write_text("x")
    assert CompanionFiles.key("CI_Stefano_retro.jpeg") == "ci stefano"
    assert [p.name for p in CompanionFiles.of(tmp_path / "CI_Stefano_retro.jpeg")] == ["CI_Stefano_fronte.jpeg"]
    assert CompanionFiles.of(tmp_path / "fattura.pdf") == []


def test_the_back_side_is_placed_with_what_the_front_says(tmp_path):
    home, index = _home(tmp_path)
    back = home / "Downloads" / "retro.jpeg"
    back.write_text("x")
    index.upsert({"path": str(back), "name": back.name, "ext": ".jpeg", "size": 1, "mtime": 0.0,
                  "category": "immagini", "title": "", "description": "codice a barre", "text": ""})
    front = index.get(home / "Downloads" / "F24_Rossi_marzo.pdf")
    choices = asyncio.run(PlacementAdvisor(None, index, home).suggest(index.get(back), [front]))
    assert choices[0].display == "~/Documents/Clienti/Rossi"


def test_two_sides_are_the_same_document_when_the_ai_finds_the_same_number_or_holder():
    from folder_intelligence.placing.document_match import DocumentMatch

    front = {"text": "CARTA DI IDENTITÀ BASSETTO STEFANO CA7 0719RS",
             "metadata": {"fields": {"kind": "id_document", "number": "CA7 0719RS", "holder": "Stefano Bassetto"}}}
    back = {"text": "C<ITACA70719RS5<<<< BASSETTO<<STEFANO",
            "metadata": {"fields": {"kind": "id_document", "holder": "BASSETTO STEFANO"}}}
    other_card = {"text": "CA1 2345AB", "metadata": {"fields": {"kind": "id_document", "number": "CA12345AB",
                                                                  "holder": "Gianni Rossi"}}}
    invoice = {"text": "CA70719RS", "metadata": {"fields": {"kind": "invoice", "number": "CA70719RS"}}}
    assert DocumentMatch.same(front, back)          # stesso numero (anche nella riga MRZ) e stesso titolare
    assert not DocumentMatch.same(front, other_card)
    assert not DocumentMatch.same(front, invoice)   # tipo diverso
