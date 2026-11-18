import re

from ..i18n import N_, _
from ..intents import _FOLDER_WORD_RE, Intent, normalize
from ..models import format_size
from ..threads import run_blocking
from .. import vocab
from .base import Command, CommandResult, Request

SIMILAR_WORDS = vocab.words("similar.words")
IMAGE_WORDS = vocab.words("similar.images")
DOC_WORDS = vocab.words("similar.documents")
SHOW_GROUPS = 12
SHOW_FILES = 6


class SimilarCommand(Command):
    name = "similar"
    group = "analisi"
    description = N_("similar.finds_similar_but_not_identical_photos")
    examples = (N_("common.find_similar_photos"), N_("similar.find_similar_items_documents"), N_("similar.are_there_almost_identical_documents"))
    priority = 27
    params = ("kind", "strictness")

    def match(self, req: Request):
        if not req.has(*SIMILAR_WORDS):
            return None
        # "in ~/Documents" o "nella cartella Immagini" indicano dove cercare, non cosa
        what = _FOLDER_WORD_RE.sub(" ", req.text)
        what = normalize(re.sub(r"\S*/\S*", " ", what))
        images = any(w in what for w in IMAGE_WORDS)
        docs = any(w in what for w in DOC_WORDS)
        kind = "images" if images and not docs else "documents" if docs and not images else "all"
        strict = "strict" if req.has(*vocab.words("similar.strict")) else \
            "loose" if req.has(*vocab.words("similar.loose")) else "normal"
        return {"kind": kind, "strictness": strict}

    async def run(self, ctx, intent: Intent) -> str:
        from .. import similarity as sim

        kind = intent.args.get("kind", "all")
        if kind not in ("all", "images", "documents"):
            kind = "all"
        threshold = {"strict": sim.STRICT, "loose": sim.LOOSE}.get(intent.args.get("strictness"), sim.NORMAL)
        scan = await ctx.get_scan(intent.path)
        index = ctx.intelligence.index

        # i documenti si confrontano sul testo: se la cartella non è mai stata letta, chiediamolo
        if kind == "documents":
            question = await ctx.require_index(scan, lambda: self.run(ctx, intent),
                                               _("similar.compare_content_documents"))
            if question:
                return question

        what = {"images": N_("similar.photos"), "documents": N_("similar.documents_2")}.get(kind, N_("similar.photos_documents"))
        ctx.status(_("similar.looking_similar", what=_(what), root=scan.root))
        res = await run_blocking(sim.find_similar, scan.files, index, kind, threshold,
                                 ctx.progress, ctx.cancel)

        data = {"root": str(scan.root), "kind": kind, "threshold": threshold,
                "groups": [g.to_dict() for g in res.groups],
                "images_checked": res.images_checked, "images_skipped": res.images_skipped,
                "documents_checked": res.documents_checked,
                "documents_not_indexed": res.documents_not_indexed, "errors": res.errors[:50]}

        lines: list[str] = []
        photo_groups = [g for g in res.groups if g.kind == "foto"]
        doc_groups = [g for g in res.groups if g.kind == "documenti"]
        if not res.groups:
            lines.append(_("similar.no_similar_items_found", root=scan.root))
        else:
            parts = []
            if photo_groups:
                parts.append(_("similar.groups_photos", n=len(photo_groups)))
            if doc_groups:
                parts.append(_("similar.groups_documents", n=len(doc_groups)))
            lines.append(_("similar.found_similar", what=_("similar.text").join(parts), root=scan.root))
            for i, g in enumerate(res.groups[:SHOW_GROUPS], 1):
                icon = "📷 " if g.kind == "foto" else "📄"
                total = sum(f.size_bytes for f in g.files)
                lines.append(f"\n[{i}] {icon} {g.reason} — " + _("common.files_2", n=len(g.files)) + f", {format_size(total)}")
                for f in g.files[:SHOW_FILES]:
                    note = g.details.get(str(f.path), "")
                    lines.append(f"    {self.rel(f.path, scan.root)}" + (f"  · {note}" if note else ""))
                if len(g.files) > SHOW_FILES:
                    lines.append(_("similar.more", n=len(g.files) - SHOW_FILES))
            if len(res.groups) > SHOW_GROUPS:
                lines.append("\n" + _("similar.more_groups_full_list_data_api",
                                       n=len(res.groups) - SHOW_GROUPS))
            lines.append("\n" + _("similar.these_are_suggestions_dont_move"))

        notes = []
        if kind in ("all", "images"):
            notes.append(_("similar.photos_compared", n=res.images_checked))
            if res.images_skipped:
                notes.append(_("similar.older_photos_not_checked_limit",
                               n=res.images_skipped, limit=sim.MAX_IMAGES))
        if kind in ("all", "documents") and res.documents_checked:
            notes.append(_("similar.documents", n=res.documents_checked))
            if res.documents_not_indexed:
                notes.append(_("similar.not_read_yet_compared_name_only", n=res.documents_not_indexed))
        if scan.cloud_only_count:
            notes.append(_("similar.icloud_only_files_skipped", n=scan.cloud_only_count))
        if res.errors:
            notes.append(_("similar.unreadable_files", n=len(res.errors)))
        if notes:
            lines.append("\n💡 " + " · ".join(notes))
        return CommandResult("\n".join(lines), data)
