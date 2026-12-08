import re

from ..i18n import N_, _
from ..intents import Intent, normalize
from pathlib import Path

from .. import results
from ..models import ScanResult, format_size
from ..results import MAX_HITS
from .. import vocab
from .base import Command, CommandResult, Request


KIND_LABELS = {"ai_models": N_("search.kind.ai_models"), "audio": N_("search.kind.audio"),
               "video": N_("search.kind.video"), "images": N_("search.kind.images"),
               "email": N_("search.kind.email"), "pdf": N_("search.kind.pdf")}


class SearchCommand(Command):
    name = "search"
    group = "ricerca"
    description = N_("search.searches_files_name_content_meaning_including")
    examples = (N_("common.search_receipt_hotel_rome"), N_("search.find_beach_photos"))
    priority = 40
    params = ("query",)

    def match(self, req: Request):
        m = req.search(rf"\b(?:{vocab.alt('search.verbs')})\s+(?:(?:{vocab.alt('search.articles')})(?:\s+|(?<=')))?"
                       rf"(?:(?:{vocab.alt('search.files')})\s+)?(.+)")
        if not m or req.has(*vocab.words("duplicates.words")):
            return None
        query = re.sub(rf"\b({vocab.alt('search.folder_suffix')})\s+(?:(?:{vocab.alt('search.folder_article')})\s+)?"
                       rf"({vocab.alt('common.folder')}).*$", "", m.group(1))
        # "… in ~/Progetti": il percorso dice dove cercare, non cosa
        query = re.sub(rf"\s*(?:\b(?:{vocab.alt('search.folder_suffix')})\s+)?(?<!\S)(?:~/|/)\S*", " ", query).strip(" ?.!")
        return {"query": query}

    async def run(self, ctx, intent: Intent) -> str:
        from .. import owner
        from ..searching import QueryIntent, ResultRanker

        wanted = QueryIntent.parse(owner.without_owner(str(intent.args.get("query", "")).strip())) \
            .with_sentence(getattr(ctx, "request_text", "") or "")
        query = wanted.text   # senza "mio" e "aggiornato", con i sinonimi (cv → curriculum)
        explicit = intent.path is not None
        if wanted.type_only:   # "i modelli AI in ~/Progetti", "i vocali": file di quel tipo, non testo
            scan = await ctx.get_scan(intent.path) if explicit else None
            return await self._list_type(ctx, wanted, scan)
        if not query:
            return _("search.what_should_search_search_invoice_search")
        # cartella nominata ("cerca … in Documenti") → solo lì; altrimenti ovunque: tutte le cartelle
        # indicizzate + Spotlight nella home (la cartella di lavoro non fa da confine)
        # la cartella di lavoro si scansiona solo se è nominata o è già in memoria: una ricerca "ovunque"
        # usa l'indice di tutto il Mac, e scansionare Download a ogni avvio costava minuti
        here = ctx.resolve(intent.path)
        indexed = ctx.intelligence.index.stats()["documents"] > 0   # senza indice il nome in cartella è tutto
        scan = await ctx.get_scan(intent.path) if explicit or here in ctx.scans or not indexed \
            else ScanResult(here, [], [])
        # "mio"/"aggiornato": più candidati, poi i tuoi e i più recenti in cima (il più nuovo non deve
        # restare fuori solo perché la parola compare meno volte che in un'email)
        wide = MAX_HITS * 4 if (wanted.recent or wanted.mine) else MAX_HITS
        hits = await ctx.intelligence.search(query, scan.root if explicit else None, wide,
                                             names=[f.path for f in scan.files])
        hits = ResultRanker(owner.name()).rank(hits, wanted)[:MAX_HITS]
        # filtro rapido anche per estensione/categoria ("cerca pdf", "cerca immagini")
        terms = normalize(query).split()
        ext_terms = {f".{t.lstrip('.')}" for t in terms}
        quick = [f for f in scan.files if f.extension in ext_terms or f.category in terms]
        seen = {h.path for h in hits}
        quick = [f for f in quick if str(f.path) not in seen]

        if not hits and not quick:
            q = await ctx.require_index(scan, lambda: self.run(ctx, intent),
                                        _("search.search_inside_documents_pdfs_images"))
            if q:
                return _("search.no_file_has_its_name", query=query) + "\n" + q
            indexed = ctx.intelligence.index.stats(scan.root)["documents"]
            readable = sum(1 for f in scan.files if not f.cloud_only)
            msg = _("search.no_relevant_files", query=query, root=scan.root)
            if readable > indexed:
                msg += "\n" + _("search.have_read_content_files_out_type", n=indexed, total=readable)
            return CommandResult(msg, {"query": query, "root": str(scan.root), "items": [],
                                       "indexed": indexed, "readable": readable})

        data = {"query": query, "root": str(scan.root), "items": [
            {"path": h.path, "score": round(h.score, 4), "matched_by": list(dict.fromkeys(h.sources)),
             "snippet": h.snippet, **{k: (h.doc or {}).get(k) for k in ("title", "description", "category", "tags")}}
            for h in hits], "by_type": [str(f.path) for f in quick]}
        lines = [_("search.results", query=query)]
        for i, h in enumerate(hits[:15], 1):
            d = h.doc or {}
            label = d.get("title") or d.get("name") or h.path.rsplit("/", 1)[-1]
            lines.append(f"\n[{i}] {label}")
            lines.append(f"    {self.rel(h.path, scan.root if explicit else Path.home())}" + (f"  · {format_size(d['size'])}" if d.get("size") else ""))
            if d.get("description"):
                lines.append(f"    {d['description'][:160]}")
            elif h.snippet:
                lines.append(f"    …{h.snippet}…")
            lines.append(_("search.found", sources=", ".join(_(s) for s in dict.fromkeys(h.sources))))
        for f in quick[: max(0, 25 - len(hits))]:
            lines.append(f"  {format_size(f.size_bytes):>9}  {self.rel(f.path, scan.root)}")
        if not ctx.intelligence.index.stats(scan.root)["documents"]:
            # niente domanda (i risultati ci sono già): solo un suggerimento
            lines.append("\n" + _("search.content_files_has_not_been_read", root=scan.root))
        # i risultati diventano un oggetto della sessione: riquadro, filtri a parole, Finder, salvataggio
        if hits:
            rs = results.ResultSet.from_search(query, scan.root if explicit else None, hits, ctx.intelligence.index)
            self._date_from_question(rs, query)
            ctx.last_results = rs
            results.remember_query(query, rs.root, len(rs.hits))
            data["results"] = rs.to_dict()
            data["open_results"] = not ctx.pending  # se c'è una domanda in sospeso, prima quella
            data["summary"] = _("search.files_results_f4_select",
                                n=len(rs.hits), query=query, box=len(ctx.shared.get("result_sets", [])))
        return CommandResult("\n".join(lines), data)

    @staticmethod
    def _date_from_question(rs, query: str) -> None:
        """"le fatture del 2019": the year in the question filters the files, as a refinement would
        (unless no file is from then: better the closest files than an empty page)."""
        from ..results.refiner import refine

        asked = results.Filters()
        if "date" not in refine(asked, query):
            return
        rs.filters.year, rs.filters.month = asked.year, asked.month
        if not rs.visible():
            rs.filters.year = rs.filters.month = None

    async def _list_type(self, ctx, wanted, scan) -> CommandResult:
        """Elenco dei file di un tipo, i più pesanti (modelli) o i più recenti prima, anche nel box."""
        from ..searching import TypeListing

        label = ", ".join(_(KIND_LABELS[k]) for k in wanted.kinds if k in KIND_LABELS)
        paths = await TypeListing(ctx.intelligence.index).find(wanted.kinds, scan.files if scan else None,
                                                               wanted.recent)
        where = _("search.in_folder", folder=self.rel(str(scan.root), Path.home().parent).replace(
            Path.home().name, "~", 1)) if scan else _("search.everywhere")
        if not paths:
            return CommandResult(_("search.kind_none", kind=label, where=where), {"items": []})
        rs = results.ResultSet.from_paths(label, [str(p) for p in paths], ctx.intelligence.index,
                                          N_("sources.type"), limit=MAX_HITS)
        ctx.last_results = rs
        total = sum(p.stat().st_size for p in paths if p.exists())
        lines = [_("search.kind_found", n=len(paths), kind=label, where=where, size=format_size(total))]
        for p in paths[:15]:
            lines.append(f"  {format_size(p.stat().st_size):>9}  {self.rel(str(p), scan.root if scan else Path.home())}")
        if len(paths) > 15:
            lines.append(_("search.kind_more", n=len(paths) - 15))
        return CommandResult("\n".join(lines), {"items": [str(p) for p in paths], "results": rs.to_dict(),
                                                 "open_results": True})

