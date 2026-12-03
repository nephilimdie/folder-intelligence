"""Cerca per foto: trascina un'immagine nella chat (o scrivi il percorso) e trova dove sono la stessa
foto, le sue copie, i ritagli e le foto con lo stesso contenuto."""

from __future__ import annotations

from pathlib import Path

from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, CommandResult, Request

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".tif", ".tiff", ".gif", ".bmp"}
LABELS = {"same": N_("find_photo.same"), "crop": N_("find_photo.crop"), "geometric": N_("find_photo.geometric"),
          "content": N_("find_photo.content")}


class FindPhotoCommand(Command):
    name = "find_photo"
    group = "ricerca"
    description = N_("find_photo.description")
    examples = (N_("find_photo.example_where"), N_("find_photo.example_similar"))
    priority = 25
    params = ()
    param_docs = {}

    def match(self, req: Request):
        image = next((p for p in req.paths if p.suffix.lower() in IMAGE_EXT), None)
        if image is None or not req.has(*vocab.words("find_photo.words")):
            return None
        return {"path": image}

    def preview(self, ctx, intent: Intent) -> str:
        return _("find_photo.preview", name=Path(str(intent.path)).name)

    async def run(self, ctx, intent: Intent) -> str:
        from .. import results
        from ..photo_search import PhotoFinder
        from ..threads import run_blocking

        reference = Path(str(intent.path or "")).expanduser()
        if not reference.is_file() or reference.suffix.lower() not in IMAGE_EXT:
            return _("find_photo.need_image")
        if ctx.intelligence.index.get(reference) is None:   # per "stesso contenuto" serve il suo significato
            await ctx.intelligence.analyze(reference, deep=False)
        finder = PhotoFinder(ctx.intelligence.index)
        ctx.status(_("find_photo.comparing"))
        matches = await run_blocking(finder.find, reference, None, ctx.progress, ctx.cancel, timeout=1800)
        ctx.intelligence.index.flush(force=True)   # le firme calcolate restano per la prossima volta
        if not matches:
            return _("find_photo.nothing", name=reference.name)
        rs = results.ResultSet.from_paths(_("find_photo.box", name=reference.name), [m.path for m in matches],
                                          ctx.intelligence.index, N_("sources.photo"), limit=None)
        for hit, m in zip(rs.hits, matches):
            hit.title = f"{_(LABELS[m.kind.value])} · {hit.title}"
            hit.score = m.score
        ctx.last_results = rs
        counts = {k: sum(1 for m in matches if m.kind.value == k) for k in LABELS}
        lines = [_("find_photo.found", name=reference.name, n=len(matches))]
        lines += [f"  {_(LABELS[k])}: {n}" for k, n in counts.items() if n]
        for m in matches[:12]:
            lines.append(f"  [{_(LABELS[m.kind.value])} {m.score:.0%}] {m.path.replace(str(Path.home()), '~')}")
        if len(matches) > 12:
            lines.append(_("find_photo.more_in_box", n=len(matches) - 12))
        return CommandResult("\n".join(lines), {"items": [{"path": m.path, "kind": m.kind.value, "score": m.score}
                                                          for m in matches], "results": rs.to_dict()})
