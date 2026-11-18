from .. import exporter
from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, CommandResult, Request


class ExportCommand(Command):
    name = "export"
    group = "analisi"
    description = N_("export.saves_report_folder_md_json_csv")
    examples = (N_("export.export_report_csv"),)
    keywords = vocab.words("export.keywords")
    priority = 24
    params = ("format",)

    def match(self, req: Request):
        if not req.has(*self.keywords):
            return None
        fmt = "json" if "json" in req.words else "csv" if ({"csv", "excel"} & req.words) else "md"
        return {"format": fmt}

    async def run(self, ctx, intent: Intent) -> str:
        scan = await ctx.get_scan(None)
        await ctx.get_duplicates(scan)
        await ctx.ensure_classified(scan)
        out = intent.path if intent.path and intent.path.suffix else None
        path = await ctx.blocking(exporter.export, scan, intent.args.get("format", "md"), out)
        return CommandResult(_("common.report_saved", path=path), {"path": str(path)})
