"""File spostati o rinominati (Finder, altre app): si riusa l'analisi invece di rifarla.

Uno spostamento o una rinomina non cambiano dimensione né data di modifica: se nell'indice c'è un solo
file con la stessa estensione, dimensione e data, il cui percorso non esiste più, è lo stesso file.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any


class MovedFiles:
    def __init__(self, index: Any) -> None:
        self.index = index

    def adopt(self, path: Path, st: os.stat_result) -> bool:
        """True se `path` è un file già analizzato altrove (l'indice ora punta al nuovo percorso)."""
        try:
            with self.index.conn() as c:
                rows = c.execute("SELECT path FROM docs WHERE size=? AND ext=? AND ABS(mtime-?) < 1 "
                                 "AND error IS NULL AND path != ?",
                                 (st.st_size, path.suffix.lower(), st.st_mtime, str(path))).fetchall()
        except Exception:
            return False
        gone = [r["path"] for r in rows if not Path(r["path"]).exists()]
        if len(gone) != 1:
            return False   # nessuno o ambiguo: meglio rileggerlo
        self.index.move(gone[0], str(path))
        return True
