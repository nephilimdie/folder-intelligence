"""Audio e video: metadati con ffprobe; per i video un fotogramma descritto dal modello visivo."""

from __future__ import annotations

from pathlib import Path

from .. import shell
from .base import ExtractContext, Extraction, Extractor

def frame_prompt() -> str:
    from .. import prompts
    return prompts.instruction("vision.video_frame", language=prompts.INDEX_LANGUAGE)


class MediaExtractor(Extractor):
    name = "media"
    priority = 50
    extensions = frozenset({".mp3", ".wav", ".flac", ".aac", ".m4a", ".ogg", ".aiff", ".opus",
                            ".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v", ".wmv", ".mpg", ".mpeg"})

    async def available(self, ctx: ExtractContext) -> bool:
        return shell.which("ffprobe") is not None

    async def extract(self, path: Path, ctx: ExtractContext) -> Extraction | None:
        probe = await shell.ffprobe(path)
        if not probe:
            return None
        fmt = probe.get("format", {})
        tags = {k.lower(): v for k, v in (fmt.get("tags") or {}).items()}
        meta: dict = {}
        try:
            meta["duration_s"] = round(float(fmt.get("duration", 0)), 1)
        except ValueError:
            pass
        video = next((s for s in probe.get("streams", []) if s.get("codec_type") == "video"
                      and s.get("disposition", {}).get("attached_pic") != 1), None)
        if video:
            meta["resolution"] = f"{video.get('width')}x{video.get('height')}"
            meta["video_codec"] = video.get("codec_name")
        for k in ("title", "artist", "album", "album_artist", "genre", "date", "comment",
                  "creation_time", "location", "com.apple.quicktime.location.iso6709",
                  "com.apple.quicktime.model"):
            if tags.get(k):
                meta[k.split(".")[-1]] = tags[k]
        text = "\n".join(f"{k}: {v}" for k, v in meta.items())
        description = ""
        engine = self.name
        if video and shell.which("ffmpeg") and await ctx.vision_ok():
            frame = ctx.tmpdir / f"frame-{abs(hash(str(path)))}.jpg"
            at = max(0.0, float(meta.get("duration_s", 0)) / 3)
            await shell.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{at:.1f}", "-i", str(path),
                             "-frames:v", "1", "-vf", "scale=1024:-2", str(frame)], timeout=60)
            if frame.exists():
                try:
                    description = await ctx.ai.describe_image(frame, frame_prompt())  # type: ignore[union-attr]
                    engine += "+vision"
                except Exception:
                    pass
                frame.unlink(missing_ok=True)
        if ctx.deep and ctx.transcriber is not None:
            transcript = await self._transcribe(path, ctx)
            # tried and failed (no audio track, unreadable): marked, so it is not queued again forever
            meta["transcribed"] = transcript is not None
            if transcript is not None:
                meta.update(transcribed=True, spoken_language=transcript.language)
                if not transcript.empty:
                    text = f"{text}\n\nTranscript:\n{transcript.text}"[: ctx.max_chars]
                    engine += "+" + transcript.engine
        return Extraction(text=text, description=description, metadata=meta, engine=engine)

    @staticmethod
    async def _transcribe(path: Path, ctx: ExtractContext):
        """Il parlato del file (al massimo i primi minuti impostati), oppure None se non riesce."""
        from ..threads import run_blocking

        try:
            return await run_blocking(ctx.transcriber.transcribe, path, ctx.audio_max_seconds,  # type: ignore[union-attr]
                                      timeout=ctx.audio_max_seconds + 300)
        except Exception:
            return None
