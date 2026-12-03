"""Parlato di audio e video come testo cercabile (Whisper locale)."""

from __future__ import annotations

from .audio_queue import AudioQueue
from .mlx_whisper_transcriber import MlxWhisperTranscriber
from .transcriber import Transcriber
from .transcript import Transcript


def build_transcriber() -> Transcriber | None:
    """Il motore di trascrizione scelto nelle impostazioni, se attivo e installato."""
    from .. import settings

    prefs = settings.load()
    if not prefs.audio_transcription:
        return None
    engine = MlxWhisperTranscriber(prefs.audio_model)
    return engine if engine.available() else None


__all__ = ["AudioQueue", "MlxWhisperTranscriber", "Transcriber", "Transcript", "build_transcriber"]
