"""Riconosce il tipo di un file dal nome (non dal contenuto): "i modelli AI", "i vocali", "i pdf".

I modelli AI si riconoscono dall'estensione dei pesi; i `.bin` solo se sono pesi di un modello (nome con
"model", oppure un `config.json` accanto come nei modelli di Hugging Face): gli altri `.bin` sono dati."""

from __future__ import annotations

from pathlib import Path

from ..results.constants import TYPE_GROUPS

MODEL_EXT = {".gguf", ".safetensors", ".onnx", ".pt", ".pth", ".ckpt", ".mlmodel", ".tflite", ".h5", ".keras",
             ".mlx", ".ggml"}


class FileKinds:
    @staticmethod
    def matches(path: Path, kinds: tuple[str, ...]) -> bool:
        ext = path.suffix.lower()
        for kind in kinds:
            if kind == "ai_models":
                if ext in MODEL_EXT or (ext == ".bin" and ("model" in path.name.lower()
                                                            or (path.parent / "config.json").exists())):
                    return True
            elif ext in TYPE_GROUPS.get(kind, set()):
                return True
        return False

    @staticmethod
    def extensions(kinds: tuple[str, ...]) -> set[str]:
        """Estensioni da chiedere a Spotlight (i .bin si filtrano dopo con `matches`)."""
        out: set[str] = set()
        for kind in kinds:
            out |= (MODEL_EXT | {".bin"}) if kind == "ai_models" else TYPE_GROUPS.get(kind, set())
        return out

    @staticmethod
    def biggest_first(kinds: tuple[str, ...]) -> bool:
        return "ai_models" in kinds   # dei modelli interessa quanto pesano; degli altri, i più recenti
