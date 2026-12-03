"""Repository delle firme visive, nell'indice cifrato: la seconda ricerca per foto è istantanea."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .image_signature import ImageSignature

SCHEMA = ("CREATE TABLE IF NOT EXISTS photo_signatures("
          "path TEXT PRIMARY KEY, size INTEGER, mtime REAL, signature BLOB)")


class SignatureRepository:
    def __init__(self, index: Any) -> None:
        self.index = index
        with index.conn() as c:
            c.execute(SCHEMA)

    def known(self) -> dict[str, tuple[int, float, ImageSignature]]:
        with self.index.conn() as c:
            rows = c.execute("SELECT path, size, mtime, signature FROM photo_signatures").fetchall()
        return {r["path"]: (r["size"], r["mtime"], ImageSignature.from_blob(r["signature"])) for r in rows}

    def save(self, path: Path, size: int, mtime: float, signature: ImageSignature) -> None:
        with self.index.conn() as c:
            c.execute("INSERT OR REPLACE INTO photo_signatures(path, size, mtime, signature) VALUES (?,?,?,?)",
                      (str(path), size, mtime, signature.to_blob()))
