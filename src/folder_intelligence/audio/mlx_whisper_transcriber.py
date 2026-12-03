"""Whisper sulla GPU dei Mac con chip Apple (mlx-whisper): locale, riconosce la lingua da solo.

Il modello (~1,6 GB per large-v3-turbo) si scarica una volta da Hugging Face; l'audio non esce dal Mac.
Una trascrizione alla volta: la GPU è condivisa con gli altri modelli."""

from __future__ import annotations

import importlib.util
import platform
import threading
from pathlib import Path

from .transcriber import Transcriber
from .transcript import Transcript

DEFAULT_MODEL = "mlx-community/whisper-large-v3-turbo"


class MlxWhisperTranscriber(Transcriber):
    name = "mlx-whisper"
    _lock = threading.Lock()

    def __init__(self, model: str = DEFAULT_MODEL) -> None:
        self.model = model or DEFAULT_MODEL

    def available(self) -> bool:
        return platform.machine() == "arm64" and importlib.util.find_spec("mlx_whisper") is not None

    def transcribe(self, path: Path, max_seconds: float) -> Transcript:
        import mlx_whisper

        with self._lock:
            result = mlx_whisper.transcribe(str(path), path_or_hf_repo=self.model, verbose=None,
                                            clip_timestamps=f"0,{max_seconds:.0f}",
                                            condition_on_previous_text=False)   # niente frasi ripetute all'infinito
        segments = result.get("segments") or []
        heard = max((float(s.get("end", 0)) for s in segments), default=0.0)
        return Transcript(str(result.get("text") or "").strip(), str(result.get("language") or ""), heard, self.name)
