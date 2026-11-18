import re
import time

from ..i18n import N_, _, category
from ..intents import Intent
from ..models import format_size
from .. import results
from .. import vocab
from .base import Command, CommandResult

DUP_WORDS = vocab.words("duplicates.words")
# "cancella tutto" / "eliminali" valgono come dedupe solo se la frase non dice altro
# (es. "cancella tutti i file pdf" NON deve diventare "cancella i duplicati")
_BARE_DELETE = re.compile(vocab.alt("dedupe.bare_delete"))
MAX_SCAN_AGE = 120  # s: oltre, i file potrebbero essere cambiati dal Finder → riscansione


async def fresh_scan(ctx, path):
    scan = await ctx.get_scan(path)
    if time.time() - getattr(scan, "created", time.time()) > MAX_SCAN_AGE:
        scan = await ctx.get_scan(path, refresh=True)
    return scan


async def duplicates_scan(ctx, path):
    """Cartella nominata → solo lì; altrimenti ovunque (Downloads, Scrivania, Documenti, iCloud…)."""
    if path is not None:
        scan = await fresh_scan(ctx, path)
        await ctx.get_duplicates(scan)
        return scan
    from ..duplicate_scope import everywhere

    return await everywhere(ctx)


def _note(g, f) -> str:
    return "  " + _("duplicates.hardlink_apfs_clone_takes_no_extra") if g.shares_storage(f) else ""


class DuplicatesCommand(Command):
    name = "duplicates"
    group = "analisi"
    description = N_("duplicates.finds_duplicate_files_same_content")
    examples = (N_("common.find_duplicates"), N_("duplicates.are_there_duplicates_downloads_folder"))
    keywords = DUP_WORDS
    priority = 31

    async def run(self, ctx, intent: Intent) -> str:
        scan = await duplicates_scan(ctx, intent.path)
        where = scan.root if intent.path is not None else _("duplicates.downloads_desktop_documents_icloud_drive_watched")
        data = {"root": str(scan.root), "groups": [g.to_dict() for g in scan.duplicates],
                "wasted_bytes": scan.wasted_bytes, "skipped": [e for e in scan.errors if "timeout" in e][:50],
                "cloud_only_files": scan.cloud_only_count}
        if not scan.duplicates:
            return CommandResult(_("duplicates.no_duplicate_files", root=where) + ctx.skipped_note(scan), data)
        lines = [_("duplicates.found_groups_duplicates_copies_recoverable",
                   groups=len(scan.duplicates), root=where, copies=scan.duplicate_file_count,
                   size=format_size(scan.wasted_bytes))]
        for i, g in enumerate(scan.duplicates[:10], 1):
            lines.append(f"\n[{i}] {g.keep.name} — {format_size(g.size_bytes)} × {len(g.files)} ({category(g.keep.category)})")
            lines.append(_("duplicates.keep", path=self.rel(g.keep.path, scan.root)))
            for f in g.extras[:5]:
                lines.append(_("duplicates.copy", path=self.rel(f.path, scan.root)) + _note(g, f))
            if len(g.extras) > 5:
                lines.append(_("duplicates.more_copies", n=len(g.extras) - 5))
        if len(scan.duplicates) > 10:
            lines.append("\n" + _("duplicates.more_groups_use_export_report_full",
                                  n=len(scan.duplicates) - 10))
        lines.append(ctx.skipped_note(scan).strip() or "")
        # le copie (non i file da tenere) diventano risultati: etichette, filtri e Finder valgono su di loro
        copies = [str(f.path) for g in scan.duplicates for f in g.extras]
        rs = results.ResultSet.from_paths(_("common.duplicate_copies"), copies, ctx.intelligence.index, N_("sources.duplicates"), limit=None)
        ctx.last_results = rs
        data["results"] = rs.to_dict()
        lines.append("\n" + _("duplicates.how_do_want_proceed_delete_duplicates",
                               n=len(copies)))
        return CommandResult("\n".join(line for line in lines if line is not None), data)
