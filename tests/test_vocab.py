"""Vocabolario interno: ogni chiave usata dal codice esiste in ogni lingua, con lo stesso tipo."""

import ast
import re

import pytest

from folder_intelligence import i18n, vocab
from folder_intelligence.i18n_extract import PACKAGE

FUNCTIONS = {"words", "alt", "table", "groups", "in_language"}


def used_keys() -> dict[str, str]:
    found = {}
    for path in PACKAGE.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in FUNCTIONS
                    and isinstance(node.func.value, ast.Name) and node.func.value.id == "vocab"
                    and node.args and isinstance(node.args[0], ast.Constant)):
                found[node.args[0].value] = f"{path.relative_to(PACKAGE)}:{node.lineno}"
    return found


def test_the_code_uses_the_vocabulary():
    assert len(used_keys()) > 100


@pytest.mark.parametrize("code", i18n.SUPPORTED)
def test_every_used_key_exists_in_every_language(code):
    missing = [f"{k} ({where})" for k, where in used_keys().items() if vocab.in_language(k, code) is None]
    assert not missing, missing


def test_same_kind_of_value_in_every_language():
    for key in used_keys():
        kinds = {type(vocab.in_language(key, code)).__name__ for code in i18n.SUPPORTED}
        assert len(kinds) == 1, (key, kinds)


def test_every_entry_is_a_valid_regex_fragment():
    for key in used_keys():
        if isinstance(vocab.in_language(key, "it"), list):
            re.compile(vocab.alt(key))


def test_all_languages_are_recognized_together():
    assert "duplicat" in vocab.words("duplicates.words") and "duplicate" in vocab.words("duplicates.words")
    assert vocab.table("dates.months")["marzo"] == vocab.table("dates.months")["march"] == 3
    assert set(vocab.groups("refine.types")["pdf"]) >= {"pdf", "scansion", "scan"}
    assert vocab.alt("nothing.here") == "(?!)"  # una voce vuota non deve corrispondere a tutto
