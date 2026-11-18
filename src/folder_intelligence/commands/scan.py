from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, Request
from .summary import summary_text


class ScanCommand(Command):
    name = "scan"
    group = "analisi"
    description = N_("scan.analyzes_folder_fast_names_sizes_only")
    examples = (N_("scan.analyze_downloads_folder"), N_("scan.analyze_desktop"))
    keywords = vocab.words("scan.keywords")
    priority = 50

    def match(self, req: Request):
        if req.has(*self.keywords) or (req.paths and len(req.words) <= 4):
            return {}
        return None

    async def run(self, ctx, intent: Intent) -> str:
        scan = await ctx.get_scan(intent.path, refresh=True)
        if intent.path is not None:
            ctx.directory = scan.root
        await ctx.memory.save("scan", _("scan.scan_files", root=scan.root, n=len(scan.files)),
                              {"root": str(scan.root)})
        return summary_text(ctx, scan)
