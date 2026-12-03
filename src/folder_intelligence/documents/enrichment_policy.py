"""Quali file meritano la comprensione con l'AI (secondi per file) e quali no.

Dati, codice ed email si descrivono da soli (struttura, intestazione): testo e vettori del passo
veloce bastano per cercarli; un riassunto dell'AI costerebbe ~9 s a file senza aggiungere nulla.
"""

from __future__ import annotations

from pathlib import Path
from .email_header import EXTENSIONS as EMAIL

DATA = {".json", ".csv", ".tsv", ".xml", ".yaml", ".yml", ".log", ".ini", ".plist", ".swf", ".sql"}
CODE = {".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".c", ".cpp", ".h", ".go", ".rs", ".rb", ".php",
        ".sh", ".css", ".scss", ".swift", ".kt", ".m"}
SELF_DESCRIBING = frozenset(DATA | CODE | EMAIL)


class EnrichmentPolicy:
    @staticmethod
    def needs_ai(path: Path) -> bool:
        return path.suffix.lower() not in SELF_DESCRIBING

