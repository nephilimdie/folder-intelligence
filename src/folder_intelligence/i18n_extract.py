"""Chiavi dei testi usate nel codice (argomenti di _(), _n(), N_()) e confronto con i file di lingua.

    python -m folder_intelligence.i18n_extract               # chiavi usate e dove
    python -m folder_intelligence.i18n_extract --missing en  # chiavi senza testo in inglese (YAML da completare)
    python -m folder_intelligence.i18n_extract --stale it    # testi nei file di lingua non più usati
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import yaml

PACKAGE = Path(__file__).parent
WRAPPERS = ("_", "N_", "_n")


def keys() -> dict[str, list[str]]:
    """{chiave: [file:riga, …]} per ogni chiave letterale nel codice, più categorie e cartelle."""
    found: dict[str, list[str]] = {}
    for path in sorted(PACKAGE.rglob("*.py")):
        if path.name in ("i18n.py", "i18n_extract.py"):
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in WRAPPERS:
                if node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                    found.setdefault(node.args[0].value, []).append(f"{path.relative_to(PACKAGE)}:{node.lineno}")
    from .classifier import CATEGORIES

    for cat in CATEGORIES:  # usate in modo dinamico da i18n.category() e i18n.folder()
        found.setdefault(f"category.{cat}", []).append("classifier.py:CATEGORIES")
        found.setdefault(f"folder.{cat}", []).append("classifier.py:CATEGORIES")
    return found


def dynamic_calls() -> list[str]:
    """_(variabile): ammesse solo con chiavi già dichiarate altrove con N_() (descrizioni, etichette)."""
    out = []
    for path in sorted(PACKAGE.rglob("*.py")):
        if path.name in ("i18n.py", "i18n_extract.py"):
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in WRAPPERS:
                if node.args and not isinstance(node.args[0], ast.Constant):
                    out.append(f"{path.relative_to(PACKAGE)}:{node.lineno}")
    return out


def main(argv: list[str]) -> int:
    from .i18n import catalog

    used = keys()
    if len(argv) == 2 and argv[0] == "--missing":
        missing = {k: "" for k in used if k not in catalog(argv[1])}
        print(yaml.safe_dump(missing, allow_unicode=True, sort_keys=True) if missing else "{}")
        return 1 if missing else 0
    if len(argv) == 2 and argv[0] == "--stale":
        stale = sorted(set(catalog(argv[1])) - set(used))
        print("\n".join(stale))
        return 1 if stale else 0
    for key, where in used.items():
        print(f"{where[0]:<40} {key}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
