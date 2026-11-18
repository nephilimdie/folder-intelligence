from ..i18n import N_, _, category
from ..intents import Intent
from ..models import format_size
from .. import vocab
from .base import Command, CommandResult


class SummaryCommand(Command):
    name = "summary"
    group = "analisi"
    description = N_("summary.folder_summary_files_space_categories")
    examples = (N_("summary.summary"), N_("summary.how_much_space_does_take"))
    keywords = vocab.words("summary.keywords")
    priority = 36

    async def run(self, ctx, intent: Intent) -> str:
        return summary_text(ctx, await ctx.get_scan(intent.path))


def summary_data(ctx, scan) -> dict:
    return {
        "root": str(scan.root), "files": len(scan.files), "total_bytes": scan.total_bytes,
        "cloud_only_files": scan.cloud_only_count,
        "categories": [{"category": c, "files": len(fs), "bytes": sum(f.size_bytes for f in fs)}
                       for c, fs in scan.by_category().items()],
        "indexed_files": ctx.intelligence.index.stats(scan.root)["documents"],
        "duplicates_checked": scan.duplicates_checked,
        "duplicate_groups": len(scan.duplicates), "wasted_bytes": scan.wasted_bytes,
    }


def summary_text(ctx, scan) -> CommandResult:
    if not scan.files:
        return CommandResult(_("summary.folder_contains_no_files_excluding_hidden", root=scan.root),
                             summary_data(ctx, scan))
    lines = [f"📁 {scan.root}", _("summary.files_total", n=len(scan.files), size=format_size(scan.total_bytes))]
    cats = scan.by_category()
    lines.append(_("summary.categories") + ", ".join(f"{category(c)} {len(fs)}" for c, fs in list(cats.items())[:6]))
    if scan.cloud_only_count:
        lines.append(_("summary.icloud_only_files_not_downloaded", n=scan.cloud_only_count))
    stats = ctx.intelligence.index.stats(scan.root)
    if stats["documents"]:
        lines.append(_("summary.files_already_analyzed_content", n=stats["documents"]))
    if scan.duplicates_checked:
        if scan.duplicates:
            lines.append(_("summary.groups_duplicates_copies_recoverable",
                           groups=len(scan.duplicates), copies=scan.duplicate_file_count,
                           size=format_size(scan.wasted_bytes)))
        else:
            lines.append(_("summary.no_duplicates"))
    lines.append("\n" + _("summary.can_find_duplicates_show_me_10"))
    return CommandResult("\n".join(lines), summary_data(ctx, scan))
