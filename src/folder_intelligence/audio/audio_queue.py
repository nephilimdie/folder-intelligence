"""File audio e video già indicizzati prima della trascrizione: tornano in coda una volta, così il loro
parlato diventa cercabile alla prossima comprensione con l'AI."""

from __future__ import annotations

from typing import Any

MEDIA = (".mp3", ".wav", ".flac", ".aac", ".m4a", ".ogg", ".aiff", ".opus",
         ".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v", ".wmv", ".mpg", ".mpeg")


class AudioQueue:
    @staticmethod
    def requeue(index: Any) -> int:
        marks = ",".join("?" * len(MEDIA))
        with index.conn() as c:
            cur = c.execute(f"UPDATE docs SET metadata = json_set(metadata, '$.enriched', 0) "
                            f"WHERE ext IN ({marks}) AND json_extract(metadata, '$.transcribed') IS NULL "
                            f"AND COALESCE(json_extract(metadata, '$.enriched'), 1) != 0", MEDIA)
            return cur.rowcount
