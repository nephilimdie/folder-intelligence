"""Cerca con una foto (o con un suo pezzo) dall'app: dove sono la stessa foto, le copie e i ritagli."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import Any, Awaitable, Callable

from ..commands.base import CommandResult
from ..i18n import _

Method = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]


class PhotoMethods:
    def __init__(self, server: Any) -> None:
        self.server = server

    def methods(self) -> dict[str, Method]:
        return {"find_photo": self.find_photo}

    async def find_photo(self, params: dict[str, Any]) -> dict[str, Any]:
        """{"path": …, "crop": [x, y, w, h] in 0..1 o assente}: parte un lavoro, la risposta arriva come evento."""
        path = Path(str(params.get("path", ""))).expanduser()
        if not path.is_file():
            raise ValueError("image not found")
        crop = params.get("crop")
        ctx = self.server.assistant.fork()
        title = _("find_photo.box", name=path.name)
        return {"job": self.server.start_job(title, ctx, lambda: self._find(ctx, path, crop, title),
                                             command="find_photo").id}

    async def _find(self, ctx: Any, path: Path, crop: list[float] | None, title: str) -> CommandResult:
        from .. import results
        from ..photo_search import PhotoFinder
        from ..threads import run_blocking

        folder = Path(tempfile.mkdtemp(prefix="fi-photo-"))   # cartella privata (0700), sparisce a fine ricerca
        try:
            reference = await run_blocking(self._cut, path, crop, folder) if crop else path
            if reference is None:
                return CommandResult(_("find_photo.need_image"), {})
            index = ctx.intelligence.index
            ctx.status(_("find_photo.comparing"))
            matches = await run_blocking(PhotoFinder(index).find, reference, None, ctx.progress, ctx.cancel,
                                         bool(crop), timeout=1800)
            index.flush(force=True)   # le firme calcolate restano per la prossima volta
        finally:
            shutil.rmtree(folder, ignore_errors=True)
        found = [m for m in matches if m.path != str(path)]
        if not found:
            return CommandResult(_("find_photo.nothing", name=path.name), {})
        ctx.last_results = results.ResultSet.from_paths(title, [m.path for m in found], index, "photo")
        return CommandResult(_("find_photo.found", name=path.name, n=len(found)),
                             {"open_results": True, "matches": {m.path: _("find_photo." + m.kind.value)
                                                                for m in found}})

    @staticmethod
    def _cut(path: Path, crop: list[float], folder: Path) -> Path | None:
        """Il pezzo scelto nell'app, salvato a parte: è lui la foto da cercare."""
        import cv2

        from ..photo_search.signature_reader import SignatureReader

        img = SignatureReader().load(path, 2400)
        if img is None:
            return None
        h, w = img.shape[:2]
        x, y, cw, ch = (max(0.0, min(1.0, float(v))) for v in (list(crop) + [1, 1, 1, 1])[:4])
        x0, y0 = int(x * w), int(y * h)
        x1, y1 = min(w, x0 + max(8, int(cw * w))), min(h, y0 + max(8, int(ch * h)))
        target = folder / "pezzo.png"
        return target if cv2.imwrite(str(target), img[y0:y1, x0:x1]) else None
