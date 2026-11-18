from ..i18n import N_, _, category
from ..intents import Intent
from ..models import format_size
from .. import vocab
from .base import Command, CommandResult


class ClassifyCommand(Command):
    name = "classify"
    group = "analisi"
    description = N_("classify.groups_files_category")
    examples = (N_("classify.classify_files"), N_("classify.what_files_are_there"))
    keywords = vocab.words("classify.keywords")
    priority = 34

    async def run(self, ctx, intent: Intent) -> str:
        scan = await ctx.get_scan(intent.path)
        await ctx.ensure_classified(scan)
        if not scan.files:
            return _("classify.no_files_classify")
        lines = [_("classify.classification_files", n=len(scan.files), root=scan.root)]
        for cat, files in scan.by_category().items():
            examples = ", ".join(f.name for f in files[:3])
            more = f" (+{len(files) - 3})" if len(files) > 3 else ""
            size = format_size(sum(f.size_bytes for f in files))
            lines.append(f"  • {category(cat):<18} {len(files):>5} " + _("common.files") + f"  {size:>9}   " + _("classify.text") + f" {examples}{more}")
        by_src: dict[str, int] = {}
        for f in scan.files:
            by_src[f.source] = by_src.get(f.source, 0) + 1
        if by_src.get("index"):
            lines.append("\n" + _("classify.files_classified_their_content_index", n=by_src["index"]))
        if by_src.get("ollama"):
            lines.append(_("classify.files_classified_reading_their_text_ai", n=by_src["ollama"]))
        if not by_src.get("index"):
            lines.append("\n" + _("classify.classify_content_images_pdfs_too_index"))
        lines.append(_("classify.do_want_me_organize_them_into"))
        return CommandResult("\n".join(lines), {"root": str(scan.root), "sources": by_src, "categories": [
            {"category": c, "files": [str(f.path) for f in fs], "bytes": sum(f.size_bytes for f in fs)}
            for c, fs in scan.by_category().items()]})
