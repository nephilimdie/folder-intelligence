"""Come l'app vede un'attività: stato, avanzamento, risposta, file trovati e domanda sì/no."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..i18n import _, is_question
from ..jobs import Job
from ..results.hit import Hit

MAX_ITEMS = 60


class JobView:
    @staticmethod
    def of(job: Job, full: bool = True) -> dict[str, Any]:
        view = job.to_dict(with_result=False)
        if full and not job.active and job.result_data.get("proposal"):   # riordino con l'AI
            view["proposal"] = job.result_data["proposal"]
        if full and not job.active and job.result_data.get("placement"):   # dove mettere un file arrivato
            view["placement"] = job.result_data["placement"]
        if full and not job.active:
            view["text"] = JobView._text(job)
            results = JobView._results(job)
            if results is not None:
                view["results"] = results
                if results["kind"] == "sources":   # la risposta resta, le fonti diventano file da aprire
                    view["text"] = str(job.result_data.get("answer") or view["text"])
                else:   # i file sono l'elenco: del testo resta il riepilogo, con le parole di chi ha chiesto
                    # una domanda di seguito ha la sua risposta ("La più cara è…"); una ricerca, il conteggio
                    view["text"] = str(job.result_data.get("reply")
                                       or _("search.app_found", n=results["total"], query=job.title))
        if job.confirmation:
            from ..cli import confirmation_options

            (_yes, yes), (_no, no) = confirmation_options(job.confirmation.get("kind", ""))
            view["needs_confirmation"] = {**job.confirmation, "yes_label": yes, "no_label": no}
        return view

    @staticmethod
    def hit(hit: Hit) -> dict[str, Any]:
        return {"path": hit.path, "name": hit.name, "folder": str(Path(hit.path).parent),
                "title": hit.title, "snippet": hit.snippet, "description": hit.description,
                "size": hit.size, "mtime": hit.mtime, "date": hit.date, "amount": hit.amount}

    @staticmethod
    def _text(job: Job) -> str:
        text = job.result_text
        if job.confirmation:   # la domanda finale diventa due pulsanti nell'app
            lines = [line for line in text.rstrip().splitlines() if not is_question(line)]
            text = "\n".join(lines).rstrip()
        return text

    @staticmethod
    def _results(job: Job) -> dict[str, Any] | None:
        if job.ctx is None:
            return None
        sources = job.result_data.get("sources")
        if sources and not job.result_data.get("open_results"):
            # una risposta a una domanda: le fonti [1], [2]… diventano i file 01, 02… nello stesso ordine
            from ..results import ResultSet

            found = ResultSet.from_paths(job.title, [s["path"] for s in sources], job.ctx.intelligence.index,
                                         "sources")
            from ..results.result_table import ResultTable

            return {"kind": "sources", "query": job.title, "total": len(found.hits),
                    "items": [JobView.hit(h) for h in found.hits],
                    "table": ResultTable.of(found.hits, job.ctx.intelligence.index, job.title)}
        if not job.result_data.get("open_results"):
            return None
        found = job.ctx.last_results
        if found is None:
            return None
        hits = found.visible()
        matches = job.result_data.get("matches") or {}   # ricerca per foto: perché ogni immagine corrisponde
        items = [{**JobView.hit(h), **({"match": matches[h.path]} if h.path in matches else {})}
                 for h in hits[:MAX_ITEMS]]
        from ..results.result_table import ResultTable

        table = ResultTable.of(hits[:MAX_ITEMS], job.ctx.intelligence.index, found.query)
        return {"kind": "search", "id": found.id, "query": found.query, "root": found.root, "total": len(hits),
                "summary": job.result_data.get("summary", ""), "items": items, "table": table}
