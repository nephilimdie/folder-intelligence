"""Duplicati ovunque (tra cartelle diverse) e versioni dello stesso file."""

import asyncio
import os

from folder_intelligence.assistant import Assistant
from folder_intelligence.memory import create_memory


def test_duplicates_across_folders_keep_the_organized_copy(tmp_path, monkeypatch):
    downloads, documents = tmp_path / "Downloads", tmp_path / "Documents" / "Casa"
    downloads.mkdir()
    documents.mkdir(parents=True)
    (downloads / "contratto.pdf").write_bytes(b"%PDF contratto affitto")
    (documents / "contratto affitto.pdf").write_bytes(b"%PDF contratto affitto")
    (downloads / "preventivo.pdf").write_bytes(b"versione 1")
    (downloads / "preventivo (1).pdf").write_bytes(b"versione 2 aggiornata")
    monkeypatch.setenv("FI_DUPLICATE_ROOTS", os.pathsep.join([str(downloads), str(tmp_path / "Documents")]))
    a = Assistant(downloads, memory=create_memory("inmemory"), use_ai=False)

    async def flow():
        out = await a.handle("trova i duplicati")
        assert "contratto.pdf" in out and "Documents" in out  # trovato tra due cartelle
        group = out.data["groups"][0]
        assert group["keep"].endswith("contratto affitto.pdf")  # si tiene quello in Documenti
        assert "preventivo" not in out  # le versioni non c'entrano: solo quando le chiedi
        assert [h.name for h in a.last_results.hits] == ["contratto.pdf"]  # solo la copia
        out = await a.handle("cancella i duplicati")
        assert "contratto.pdf" in out and "preventivo" not in out.split("Confermi")[0]  # mai le versioni
        await a.handle("no")
        out = await a.handle("mostrami le versioni dei file")
        assert "preventivo (1).pdf" in out and "più recente" in out
        assert {h.name for h in a.last_results.hits} == {"preventivo.pdf", "preventivo (1).pdf"}  # nel box

    asyncio.run(flow())


def test_named_folder_limits_the_duplicates(tmp_path, monkeypatch):
    a_dir, b_dir = tmp_path / "A", tmp_path / "B"
    a_dir.mkdir()
    b_dir.mkdir()
    (a_dir / "x.txt").write_text("uguale")
    (b_dir / "x.txt").write_text("uguale")
    monkeypatch.setenv("FI_DUPLICATE_ROOTS", os.pathsep.join([str(a_dir), str(b_dir)]))
    a = Assistant(tmp_path, memory=create_memory("inmemory"), use_ai=False)
    out = asyncio.run(a.handle(f"trova i duplicati in {a_dir}"))
    assert "Nessun file duplicato" in out


def test_whatsapp_bursts_and_readmes_of_other_projects_are_not_versions(tmp_path):
    from folder_intelligence.models import FileInfo
    from folder_intelligence.versions import find_versions

    files = []
    for i, rel in enumerate(["WhatsApp Image 2026-09-09 at 09.52.45 (1).jpeg", "WhatsApp Image 2026-09-09 at 09.52.45.jpeg",
                             "a/README.md", "b/README.md", "c/offerta.pdf", "c/offerta (1).pdf"]):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x" * (i + 1))
        files.append(FileInfo(path=p, size_bytes=i + 1, modified=float(i)))
    groups = find_versions(files, {})
    assert [g.name for g in groups] == ["offerta.pdf"]


def test_the_ai_cannot_invent_a_folder_you_did_not_name():
    from folder_intelligence.commands import registry
    from folder_intelligence.router import Router

    class AI:
        model = "fake"

        async def is_available(self):
            return True

        async def generate_json(self, *a, **k):
            return {"steps": [{"command": "duplicates", "path": "~/Downloads"}]}

    router = Router(registry(), AI(), mode="ai")
    plan = asyncio.run(router.route("mi trovi i duplicati perfavore?"))
    assert plan.steps[0].path is None  # non l'hai nominata: si cerca ovunque
    plan = asyncio.run(router.route("mi trovi i duplicati in Scaricati?"))
    assert plan.steps[0].path is not None and plan.steps[0].path.name == "Downloads"
