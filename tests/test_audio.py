"""Audio e video: il parlato diventa testo cercabile; quelli indicizzati prima tornano in coda una volta."""

import asyncio
import shutil
import subprocess

import pytest

from folder_intelligence.audio import AudioQueue, Transcriber, Transcript
from folder_intelligence.index import Index
from folder_intelligence.intelligence import DocumentIntelligence


class FakeTranscriber(Transcriber):
    name = "fake"

    def available(self):
        return True

    def transcribe(self, path, max_seconds):
        return Transcript("ciao Sergio, domani porto i documenti del processo in tribunale", "it", 4.0, self.name)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="serve ffmpeg")
def test_spoken_words_become_searchable_and_old_audio_is_requeued(tmp_path):
    audio = tmp_path / "vocale.m4a"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
                    str(audio)], check=True)
    di = DocumentIntelligence(None, index=Index(), use_vision=False)
    di.transcriber = None
    asyncio.run(di.analyze_many([audio], deep=True))            # indicizzato senza trascrizione
    assert "tribunale" not in di.index.get(audio)["text"]
    assert AudioQueue.requeue(di.index) == 1                    # torna in coda una volta…
    di.transcriber, di._audio_requeued = FakeTranscriber(), True
    asyncio.run(di.enrich())
    doc = di.index.get(audio)
    assert "tribunale" in doc["text"] and doc["metadata"]["transcribed"] and doc["metadata"]["spoken_language"] == "it"
    assert AudioQueue.requeue(di.index) == 0                    # …e poi non più
    hits = asyncio.run(di.search("documenti processo tribunale", root=tmp_path))
    assert any(h.path == str(audio) for h in hits)
