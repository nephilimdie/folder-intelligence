from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, CommandResult, Request


ENRICH_NOW = 10   # fino a tanti file la comprensione con l'AI si fa subito


class IndexCommand(Command):
    name = "index"
    group = "ricerca"
    description = N_("index_content.reads_understands_content_files_text_pdf")
    examples = (N_("common.index_folder"), N_("index_content.analyze_content_files"))
    keywords = vocab.words("index.keywords")
    priority = 33
    params = ("limit", "deep")
    param_docs = {"deep": "true — understand every file with the AI now (slow), instead of in the background"}

    def match(self, req: Request):
        if not req.has(*self.keywords):
            return None
        args: dict = {}
        m = req.search(rf"\b(?:{vocab.alt('index.limit')})\s+(\d{{1,5}})\b")
        if m:
            args["limit"] = int(m.group(1))
        if req.has(*vocab.words("index.fast")):
            args["fast"] = True
        if req.has(*vocab.words("index.deep")):
            args["deep"] = True
        return args

    async def run(self, ctx, intent: Intent) -> str:
        """Due tempi: 1) passo veloce (testo, OCR, embedding) → la ricerca funziona subito;
        2) comprensione con l'AI (riassunti, immagini) sui file già cercabili."""
        scan = await ctx.get_scan(intent.path)
        limit = int(intent.args.get("limit") or ctx.index_limit or 0) or None  # None = tutti
        engine = ctx.intelligence
        ai = ctx.ai
        ctx.status(_("index_content.reading_files_text"))
        files = sorted((f for f in scan.files), key=lambda f: -f.modified)  # i più recenti prima
        fast = await engine.analyze_many([f.path for f in files], limit=limit, deep=False,
                                         progress=ctx.progress, cancel=ctx.cancel)
        engine.index.remove_missing(scan.root)
        scan.classified = False
        searchable = engine.index.stats(scan.root)["documents"]
        notify = getattr(ctx, "notify", None)
        if notify:
            notify(_("index_content.search_ready_files_can_already_search",
                     n=searchable, root=scan.root))

        deep = None
        ai_ok = bool(ai) and await ai.is_available()
        # la comprensione con l'AI costa secondi per file: subito solo se sono pochi o se lo chiedi,
        # altrimenti continua da sola quando la chat è ferma o il Mac è inattivo
        waiting = len(engine.pending_enrichment(scan.root))
        if ai_ok and not intent.args.get("fast") and (intent.args.get("deep") or waiting <= ENRICH_NOW):
            ctx.status(_("index_content.understanding_contents_ai", model=engine.index_model or ai.model))
            deep = await engine.enrich(scan.root, progress=ctx.progress, cancel=ctx.cancel)
        pending = len(engine.pending_enrichment(scan.root))

        lines = [_("index_content.searchable_files_read_now", n=searchable, root=scan.root,
                   new=fast.analyzed, s=f"{fast.seconds:.0f}")]
        if deep is not None:
            lines.append(_("index_content.understood_ai_files", n=deep.analyzed, s=f"{deep.seconds:.0f}"))
        if pending and deep is None and ai_ok:
            lines.append(_("index_content.understanding_continues_later", n=pending))
        elif pending:
            lines.append(_("index_content.files_are_still_waiting_ai_understanding", n=pending))
        if fast.skipped_fresh:
            lines.append(_("index_content.already_indexed_unchanged", n=fast.skipped_fresh))
        if fast.skipped_noncontent:
            lines.append(_("index_content.system_app_files_skipped_not_documents", n=fast.skipped_noncontent))
        if fast.skipped_cloud:
            lines.append(_("index_content.icloud_only_skipped_download_them_analyze", n=fast.skipped_cloud))
        remaining = (len(scan.files) - fast.analyzed - fast.skipped_fresh - fast.skipped_cloud
                     - fast.skipped_noncontent)
        if remaining > 0 and limit:
            lines.append(_("index_content.still_analyze_repeat_index_continue_most",
                           n=remaining, limit=limit))
        elif remaining > 0:
            lines.append(_("index_content.not_analyzed_interrupted_unreadable_repeat_index",
                           n=remaining))
        errors = fast.errors + (deep.errors if deep else [])
        if errors:
            lines.append(_("index_content.errors", n=len(errors), example=errors[0]))
        mcp = await ctx.sync_mcp(scan.root)
        if mcp:
            lines.append("  " + mcp)
        if not ai_ok:
            lines.append(_("index_content.ai_off_search_text_meaning_without"))
        lines.append("\n" + _("index_content.now_can_search_content_search_hotel"))
        return CommandResult("\n".join(lines), {
            "root": str(scan.root), "analyzed": fast.analyzed, "searchable": searchable,
            "enriched": deep.analyzed if deep else 0, "pending_enrichment": pending,
            "skipped_fresh": fast.skipped_fresh, "skipped_cloud": fast.skipped_cloud,
            "skipped_noncontent": fast.skipped_noncontent, "remaining": max(0, remaining),
            "engines": fast.engines, "errors": errors[:50],
            "seconds": round(fast.seconds + (deep.seconds if deep else 0), 1), "mcp": mcp})
