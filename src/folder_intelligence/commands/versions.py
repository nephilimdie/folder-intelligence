"""Documenti con più versioni: stesso nome ("contratto.pdf", "contratto (1).pdf") nella stessa cartella,
contenuto diverso. Solo su richiesta; si mostrano per decidere, non si toccano."""

from datetime import datetime

from .. import results
from ..i18n import N_, _
from ..intents import Intent
from ..models import format_size
from .base import Command, CommandResult, Request
from .duplicates import duplicates_scan

SHOWN = 10


class VersionsCommand(Command):
    name = "versions"
    group = "analisi"
    description = N_("Documenti con più versioni (stesso nome, contenuto diverso) nella stessa cartella")
    examples = (N_("mostrami le versioni dei file"),)
    priority = 20
    keywords = ("versioni", "versions", "stesso nome", "same name")

    def match(self, req: Request):
        return {} if req.has(*self.keywords) else None

    async def run(self, ctx, intent: Intent) -> str:
        from ..versions import find_versions

        scan = await duplicates_scan(ctx, intent.path)
        digests = {f.path: g.sha256 for g in scan.duplicates for f in g.files}
        groups = find_versions(scan.files, digests)
        if not groups:
            return _("Nessun documento con più versioni. ✅")
        lines = [_("📑 {n} documenti con più versioni (stesso nome, contenuto diverso — non li tocco, decidi tu):",
                   n=len(groups))]
        for g in groups[:SHOWN]:
            lines.append(f"  • {g.name}")
            for k, f in enumerate(g.files[:4]):
                when = datetime.fromtimestamp(f.modified).strftime("%d/%m/%Y")
                mark = "  ← " + _("più recente") if k == 0 else ""
                lines.append(f"      {when}  {format_size(f.size_bytes):>9}  {self.rel(f.path, scan.root)}{mark}")
        if len(groups) > SHOWN:
            lines.append(_("  … e altri {n}", n=len(groups) - SHOWN))
        paths = [str(f.path) for g in groups for f in g.files]
        rs = results.ResultSet.from_paths(_("versioni"), paths, ctx.intelligence.index, "versioni", limit=None)
        ctx.last_results = rs
        return CommandResult("\n".join(lines), {"versions": [[str(f.path) for f in g.files] for g in groups],
                                                "results": rs.to_dict()})
