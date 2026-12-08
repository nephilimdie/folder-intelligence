"""Ricerca: "il mio cv aggiornato" → i tuoi CV, il più recente per primo."""

from types import SimpleNamespace

from folder_intelligence.searching import QueryIntent, ResultRanker


def test_more_recent_with_accent_leaves_no_word_to_search():
    """"più recente": anche "più" se ne va, altrimenti diventa una parola che il file deve contenere."""
    w = QueryIntent.parse("il mio cv più recente")
    assert w.recent and w.mine and "più" not in w.text and "curriculum" in w.text


def test_query_intent_reads_mine_recent_and_synonyms():
    w = QueryIntent.parse("il mio CV aggiornato")
    assert w.mine and w.recent and "curriculum" in w.text and "aggiornato" not in w.text
    w = QueryIntent.parse("my latest resume")
    assert w.mine and w.recent and "curriculum" in w.text
    assert not QueryIntent.parse("le fatture di mia moglie").mine
    assert not QueryIntent.parse("photos of my son").mine
    assert QueryIntent.parse("cv").with_sentence("mi trovi il mio CV aggiornato?").mine   # l'AI ha tolto "mio"
    w = QueryIntent.parse("fattura enel")
    assert not w.mine and not w.recent and w.text == "fattura enel"


def hit(path, title, mtime, text=""):
    return SimpleNamespace(path=path, doc={"title": title, "mtime": mtime, "text": text, "metadata": {}})


def test_ranker_keeps_my_documents_newest_first_and_real_documents_before_extracts():
    hits = [hit("/a/Email/testo.txt", "Curriculum di Stefano Bassetto", 300, "Stefano Bassetto"),
            hit("/a/conferma.eml", "Email di conferma", 400, "Stefano Bassetto"),
            hit("/c/CV Janis bassetto 2020.pdf", "Curriculum Vitae di Janis", 250, "Janis Bassetto"),
            hit("/c/cvStefanoBassetto2015.pdf", "Curriculum di Stefano Bassetto", 100, "Stefano Bassetto"),
            hit("/d/Stefano_Bassetto_CV.pdf", "Stefano Bassetto Curriculum Vitae", 200, "Stefano Bassetto")]
    ranked = ResultRanker("Stefano Bassetto").rank(hits, QueryIntent.parse("il mio cv aggiornato"))
    assert [h.path for h in ranked] == ["/d/Stefano_Bassetto_CV.pdf", "/c/cvStefanoBassetto2015.pdf",
                                        "/a/Email/testo.txt", "/a/conferma.eml"]   # niente CV di Janis


def test_owner_name_falls_back_to_the_mac_user(monkeypatch):
    from folder_intelligence import owner, settings

    settings.update(owner_name="")
    assert owner.name()   # nome completo dell'utente macOS
    settings.update(owner_name="Mario Rossi")
    assert owner.name() == "Mario Rossi"


def test_a_named_file_type_comes_first_but_does_not_filter():
    w = QueryIntent.parse("il vocale dove si parla del processo")
    assert w.kinds == ("audio",) and "vocale" not in w.text and "parla" not in w.text and "processo" in w.text
    hits = [hit("/a/processo.pdf", "Atto del processo", 300), hit("/a/vocale.opus", "WhatsApp Audio", 100)]
    ranked = ResultRanker("").rank(hits, w)
    assert [h.path for h in ranked] == ["/a/vocale.opus", "/a/processo.pdf"]   # il PDF resta, dopo


def test_ai_models_are_listed_by_file_type_not_searched_as_text(tmp_path):
    import asyncio

    from folder_intelligence.assistant import Assistant
    from folder_intelligence.memory import create_memory
    from folder_intelligence.searching import FileKinds

    w = QueryIntent.parse("i modelli AI")
    assert w.type_only and w.kinds == ("ai_models",)
    assert QueryIntent.parse("modelli AI per le immagini").kinds == ("ai_models",)
    proj = tmp_path / "Progetti"
    (proj / "sd" / "vae").mkdir(parents=True)
    (proj / "sd" / "vae" / "diffusion_pytorch_model.bin").write_bytes(b"0" * 3000)
    (proj / "sd" / "unet.safetensors").write_bytes(b"0" * 5000)
    (proj / "llm.gguf").write_bytes(b"0" * 4000)
    (proj / "data.bin").write_bytes(b"0" * 9000)                 # un .bin qualsiasi non è un modello
    (proj / "app_settings.dart").write_text("final aiModel = 'model';")   # parla di modelli, non lo è
    assert FileKinds.matches(proj / "sd" / "vae" / "diffusion_pytorch_model.bin", ("ai_models",))
    assert not FileKinds.matches(proj / "data.bin", ("ai_models",))
    a = Assistant(tmp_path, memory=create_memory("inmemory"), use_ai=False)
    out = asyncio.run(a.handle(f"cerca i modelli AI in {proj}"))
    names = [h.path.rsplit("/", 1)[-1] for h in a.last_results.visible()]
    assert names == ["unet.safetensors", "llm.gguf", "diffusion_pytorch_model.bin"]   # dal più pesante
    assert "app_settings" not in str(out) and "data.bin" not in str(out)


def test_a_year_in_the_question_filters_the_files(tmp_path):
    import os
    from datetime import datetime

    from folder_intelligence.commands.search import SearchCommand
    from folder_intelligence.index import Index
    from folder_intelligence.results import ResultSet

    old, new = tmp_path / "fattura_a.pdf", tmp_path / "fattura_b.pdf"
    for path, year in ((old, 2019), (new, 2023)):
        path.write_text("fattura")
        stamp = datetime(year, 6, 1).timestamp()
        os.utime(path, (stamp, stamp))
    found = ResultSet.from_paths("fatture", [str(old), str(new)], Index(), "test")
    SearchCommand._date_from_question(found, "fatture del 2019")
    assert [h.path for h in found.visible()] == [str(old)]
    nothing = ResultSet.from_paths("fatture", [str(new)], Index(), "test")
    SearchCommand._date_from_question(nothing, "fatture del 2019")   # none from then: keep what there is
    assert [h.path for h in nothing.visible()] == [str(new)]
