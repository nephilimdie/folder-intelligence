"""Documenti con più versioni: stesso nome ("contratto.pdf", "contratto (1).pdf") nella stessa cartella,
contenuto diverso. Solo su richiesta; si mostrano per decidere, non si toccano."""

from datetime import datetime

from .. import results
from ..i18n import N_, _
from ..intents import Intent
from ..models import format_size
from .. import vocab
from .base import Command, CommandResult, Request
from .duplicates import duplicates_scan

SHOWN = 10


class VersionsCommand(Command):
    name = "versions"
    group = "analisi"
    description = N_("versions.documents_several_versions_same_name_different")
    examples = (N_("versions.show_me_file_versions"),)
    priority = 20
    keywords = vocab.words("versions.keywords")

    def match(self, req: Request):
        return {} if req.has(*self.keywords) else None

    async def run(self, ctx, intent: Intent) -> str:
        from ..versions import find_versions

        scan = await duplicates_scan(ctx, intent.path)
        digests = {f.path: g.sha256 for g in scan.duplicates for f in g.files}
        groups = find_versions(scan.files, digests)
        if not groups:
            return _("versions.no_documents_several_versions")
        lines = [_("versions.documents_several_versions_same_name_different_2",
                   n=len(groups))]
        for g in groups[:SHOWN]:
            lines.append(f"  • {g.name}")
            for k, f in enumerate(g.files[:4]):
                when = datetime.fromtimestamp(f.modified).strftime("%d/%m/%Y")
                mark = "  ← " + _("versions.most_recent") if k == 0 else ""
                lines.append(f"      {when}  {format_size(f.size_bytes):>9}  {self.rel(f.path, scan.root)}{mark}")
        if len(groups) > SHOWN:
            lines.append(_("common.more", n=len(groups) - SHOWN))
        paths = [str(f.path) for g in groups for f in g.files]
        rs = results.ResultSet.from_paths(_("versions.versions"), paths, ctx.intelligence.index, N_("sources.versions"), limit=None)
        ctx.last_results = rs
        return CommandResult("\n".join(lines), {"versions": [[str(f.path) for f in g.files] for g in groups],
                                                "results": rs.to_dict()})
