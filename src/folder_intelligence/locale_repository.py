"""Repository dei file di lingua in `locales/` (YAML), letti una volta e tenuti in memoria.

- `languages.yaml`: lingue supportate e lingua di default;
- `messages/<lingua>.yaml`: i testi dell'app per chiave ("search.found");
- `vocab/<lingua>.yaml`: le parole che i comandi riconoscono ("duplicates.words");
- `prompts/instructions.yaml` (inglese) e `prompts/examples/<lingua>.yaml`: i prompt dei modelli.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).with_name("locales")


def _read(path: Path) -> dict[str, Any]:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return {}


def _flatten(data: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    """{"search": {"found": "…"}} → {"search.found": "…"}; i plurali {one, other} restano interi."""
    out: dict[str, Any] = {}
    for key, value in data.items():
        full = f"{prefix}{key}"
        if isinstance(value, dict) and not ({"one", "other"} >= set(value) and value):
            out.update(_flatten(value, full + "."))
        else:
            out[full] = value
    return out


class LocaleRepository:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root

    @lru_cache(maxsize=None)
    def languages(self) -> dict[str, str]:
        return dict(_read(self.root / "languages.yaml").get("languages") or {"en": "English"})

    @lru_cache(maxsize=None)
    def default(self) -> str:
        return str(_read(self.root / "languages.yaml").get("default") or "en")

    @lru_cache(maxsize=None)
    def messages(self, code: str) -> dict[str, Any]:
        return _flatten(_read(self.root / "messages" / f"{code}.yaml"))

    @lru_cache(maxsize=None)
    def vocab(self, code: str) -> dict[str, Any]:
        """Annidato com'è nel file (le tabelle restano dizionari)."""
        return _read(self.root / "vocab" / f"{code}.yaml")

    @lru_cache(maxsize=None)
    def instructions(self) -> dict[str, Any]:
        return _flatten(_read(self.root / "prompts" / "instructions.yaml"))

    @lru_cache(maxsize=None)
    def examples(self, code: str) -> dict[str, Any]:
        return _flatten(_read(self.root / "prompts" / "examples" / f"{code}.yaml"))


repository = LocaleRepository()
