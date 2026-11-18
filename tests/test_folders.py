"""Cartelle conosciute: Trie dei prefissi, errori di battitura (Levenshtein), risoluzione dei nomi."""

import asyncio

from folder_intelligence import settings
from folder_intelligence.folders import FolderDirectory, FolderSource
from folder_intelligence.folders.edit_distance import levenshtein
from folder_intelligence.folders.prefix_trie import PrefixTrie


def test_trie_and_levenshtein():
    trie = PrefixTrie()
    for word in ("private", "progetti", "pictures"):
        trie.insert(word, word)
    assert sorted(trie.starting_with("pr")) == ["private", "progetti"] and trie.starting_with("x") == []
    assert levenshtein("privte", "private") == 1 and levenshtein("abc", "xyzxyz", limit=2) == 3


def make_home(tmp_path):
    home = tmp_path / "home"
    for rel in ("Documents/Private/Casa", "Documents/Lavoro", "Downloads/sub", "Pictures/foto"):
        (home / rel).mkdir(parents=True)
    return home


def test_known_folders_by_prefix_typo_and_weight(tmp_path):
    home = make_home(tmp_path)
    settings.add_folder(home / "Documents" / "Private")
    d = FolderDirectory(home=home)
    assert [f.path.name for f in d.starting_with("priv")] == ["Private"]
    assert d.starting_with("priv")[0].source is FolderSource.WATCHED  # sorvegliata: proposta per prima
    assert [f.path.name for f in d.suggest("Privte")] == ["Private"]   # errore di battitura
    assert d.resolve("private") == home / "Documents" / "Private"
    assert d.resolve("Casa") == home / "Documents" / "Private" / "Casa"   # sottocartella di una sorvegliata
    assert d.resolve("foto") == home / "Pictures" / "foto"
    assert d.resolve("nessuna") is None


def test_a_bare_folder_name_is_never_resolved_against_the_program_folder(tmp_path, monkeypatch):
    from folder_intelligence import folders
    from folder_intelligence.assistant import Assistant
    from folder_intelligence.memory import create_memory

    home = make_home(tmp_path)
    monkeypatch.setattr(folders, "_shared", FolderDirectory(home=home))
    a = Assistant(home / "Downloads", memory=create_memory("inmemory"), use_ai=False)
    from pathlib import Path

    assert a.resolve(Path("Private")) == (home / "Documents" / "Private").resolve()
    assert a.resolve(Path("sub")) == (home / "Downloads" / "sub").resolve()   # dentro la cartella di lavoro prima
    out = asyncio.run(a.handle("analizza la cartella Lavoro"))
    assert "non esiste" not in out


def test_home_scan_feeds_completion_and_skips_noise(tmp_path, monkeypatch):
    from folder_intelligence import folders
    from folder_intelligence.completion import complete
    from folder_intelligence.folders import HomeFolderScanner

    home = make_home(tmp_path)
    for rel in ("Progetti/sito/node_modules/pkg", ".nascosta/x", "Library/Caches", "Musica.app/Contents",
                "Progetti/sito/preventivi"):
        (home / rel).mkdir(parents=True)
    found = {p.relative_to(home).as_posix() for p in HomeFolderScanner(home, depth=3).scan()}
    assert "Progetti/sito/preventivi" in found and "Documents/Private/Casa" in found
    assert not any(n in f for f in found for n in ("node_modules", ".nascosta", "Library", ".app"))
    d = FolderDirectory(home=home)
    d.use_home_scan(HomeFolderScanner(home, depth=3).scan())
    monkeypatch.setattr(folders, "_shared", d)
    got = [c.display for c in complete("indicizza prevent", home / "Downloads", home)]
    assert got == ["preventivi"]  # trovata solo grazie alla scansione della home


def test_home_folders_setting_cycles(tmp_path):
    settings.update(home_folders=False)
    assert not settings.load().home_folders
    settings.update(home_folders=True, home_folders_depth=7)
    assert settings.load().home_folders_depth == 4  # valore non ammesso: si torna al default


def test_an_invented_ai_path_falls_back_to_the_known_folder(tmp_path, monkeypatch):
    from folder_intelligence import folders
    from folder_intelligence.router import _known

    home = make_home(tmp_path)
    from folder_intelligence.folders import HomeFolderScanner

    d = FolderDirectory(home=home)
    d.use_home_scan(HomeFolderScanner(home).scan())
    monkeypatch.setattr(folders, "_shared", d)
    invented = home / "Documents" / "Casa"            # il modello l'ha messa nel posto sbagliato
    assert _known(invented, "e la cartella Casa?") == home / "Documents" / "Private" / "Casa"
    assert _known(invented, f"crea {invented}") == invented   # scritta da te: resta com'è
    assert _known(home / "Downloads", "x") == home / "Downloads"
