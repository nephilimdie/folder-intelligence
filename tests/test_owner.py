"""'mi chiamo X' è un'informazione su chi usa l'app; i filtri a parole capiscono le domande di seguito."""

import asyncio

from folder_intelligence import owner, results, settings


def test_self_introduction_is_remembered_and_not_searched():
    text, name = owner.split_intro("mi cerchi la mia carta di identità, mi chiamo Stefano BAssetto")
    assert text == "mi cerchi la mia carta di identità" and name == "Stefano Bassetto"
    assert owner.split_intro("cerca le bollette") == ("cerca le bollette", None)
    owner.remember(name)
    assert settings.load().owner_name == "Stefano Bassetto"
    assert owner.without_owner("carta di identità Stefano Bassetto") == "carta di identità"
    assert owner.without_owner("Bassetto") == "Bassetto"  # se è l'unica cosa cercata, resta


def test_follow_up_modifiers_sort_the_last_results():
    hits = [results.Hit(path=f"/d/x{e}", title="x", score=1) for e in (".pdf", ".jpg", ".docx")]
    rs = results.ResultSet("carta", "", hits)
    rs.refine("è un'immagine o un pdf")
    assert sorted(h.ext for h in rs.visible()) == [".jpg", ".pdf"]


def test_assistant_strips_the_introduction(tmp_path):
    from folder_intelligence.assistant import Assistant
    from folder_intelligence.memory import create_memory

    (tmp_path / "carta_identita.pdf").write_bytes(b"%PDF-1.4")
    a = Assistant(tmp_path, memory=create_memory("inmemory"), use_ai=False)
    out = asyncio.run(a.handle("mi cerchi la carta identita, mi chiamo Mario Bianchi"))
    assert settings.load().owner_name == "Mario Bianchi" and "carta_identita.pdf" in out


class PlanningAI:
    """Modello finto del router: registra il contesto ricevuto e restituisce i piani preparati."""

    model = "fake"

    def __init__(self, *plans):
        self.plans, self.prompts = list(plans), []

    async def is_available(self):
        return True

    async def generate_json(self, prompt, system="", schema=None, model=None):
        self.prompts.append(prompt)
        return self.plans.pop(0) if self.plans else {"steps": []}


def test_the_model_sees_the_active_search_and_continues_it(tmp_path):
    """'mi cerchi un documento che sia recente?' dopo la carta d'identità: decide il modello, col contesto."""
    import os
    import time

    from folder_intelligence.assistant import Assistant
    from folder_intelligence.commands import registry
    from folder_intelligence.memory import create_memory
    from folder_intelligence.router import Router

    old, new = tmp_path / "carta_identita_2017.txt", tmp_path / "carta_identita_2024.txt"
    old.write_text("carta di identità repubblica italiana")
    new.write_text("carta di identità elettronica repubblica italiana")
    os.utime(old, (time.time() - 3000 * 86400,) * 2)
    a = Assistant(tmp_path, memory=create_memory("inmemory"), use_ai=False)
    ai = PlanningAI({"steps": [{"command": "search", "args": {"query": "carta identita"}}]},
                    {"steps": [{"command": "refine_results", "args": {"text": "che sia recente"}}]})
    async def flow():
        await a.handle("indicizza la cartella")
        a.router = Router(registry(), ai, mode="ai")
        await a.handle("mi cerchi la carta di identità")
        first = a.last_results
        out = await a.handle("mi cerchi un documento che sia recente?")
        assert "Active search" in ai.prompts[-1] and "carta identita" in ai.prompts[-1]  # il contesto c'è
        assert a.last_results is first and "Sempre sulla ricerca" in out
        assert a.last_results.visible()[0].name == "carta_identita_2024.txt"

    asyncio.run(flow())


def test_file_actions_proposed_by_the_model_ask_first(tmp_path, monkeypatch):
    from folder_intelligence.assistant import Assistant
    from folder_intelligence.commands import registry
    from folder_intelligence.memory import create_memory
    from folder_intelligence.router import Router

    (tmp_path / "bolletta.txt").write_text("bolletta luce")
    calls = []
    monkeypatch.setattr(results, "to_finder", lambda paths, name, mode=None, open_finder=True: calls.append(name)
                        or {"mode": "tag", "name": name, "added": 1, "tagged": 1, "failed": []})
    a = Assistant(tmp_path, memory=create_memory("inmemory"), use_ai=False)
    ai = PlanningAI({"steps": [{"command": "search", "args": {"query": "bolletta"}}]},
                    {"steps": [{"command": "results_to_finder", "args": {"name": "Bollette"}}]})
    async def flow():
        await a.handle("indicizza la cartella")
        a.router = Router(registry(), ai, mode="ai")
        await a.handle("cerca bolletta")
        out = await a.handle("raggruppale per ritrovarle")  # frase vaga: il modello propone l'etichetta
        assert "«Bollette»" in out and "(sì/no)" in out and not calls  # prima chiede
        await a.handle("sì")
        assert calls == ["Bollette"]

    asyncio.run(flow())


def test_a_new_subject_routed_as_a_filter_becomes_a_new_search(tmp_path):
    from folder_intelligence.assistant import Assistant
    from folder_intelligence.commands import registry
    from folder_intelligence.memory import create_memory
    from folder_intelligence.router import Router

    (tmp_path / "carta_identita.txt").write_text("carta di identità")
    (tmp_path / "codice_fiscale.txt").write_text("tessera codice fiscale")
    a = Assistant(tmp_path, memory=create_memory("inmemory"), use_ai=False)

    async def flow():
        await a.handle("indicizza la cartella")
        await a.handle("cerca carta identita")
        # il modello sbaglia e la tratta come filtro: nessun filtro riconosciuto → ricerca nuova
        a.router = Router(registry(), PlanningAI({"steps": [{"command": "refine_results",
                                                             "args": {"text": "dov'è il codice fiscale?"}}]}),
                          mode="ai")
        out = await a.handle("dov'è il codice fiscale?")
        assert "codice_fiscale.txt" in out and a.last_results.query != "carta identita"

    asyncio.run(flow())
