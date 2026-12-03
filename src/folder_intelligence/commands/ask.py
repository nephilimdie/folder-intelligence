import re
from pathlib import Path

from ..i18n import N_, _
from ..intents import Intent
from .. import vocab
from .base import Command, CommandResult, Request

QUESTION_START = vocab.words("common.question_start")


class AskCommand(Command):
    name = "ask"
    group = "ricerca"
    description = N_("ask.answers_questions_about_content_documents_citing")
    examples = (N_("ask.how_much_did_pay_hotel_rome"), N_("ask.when_does_rental_contract_expire"))
    priority = 45
    params = ("query",)

    def match(self, req: Request):
        # "su «fattura.pdf»: quanto ho pagato?" — domanda su un file preciso (tasto ? nei Risultati)
        m = re.match(rf"^\s*(?:{vocab.alt('ask.about')})\s+«(.+?)»\s*:?\s*(.*)$", req.text, re.I)
        if m:
            return {"file": m.group(1), "query": m.group(2).strip(), "path": None}
        if req.norm.endswith("?") or req.norm.startswith(QUESTION_START):
            return {"query": req.text.strip()}
        return None

    @staticmethod
    def _target_file(ctx, name):
        if not name:
            return None
        rs = ctx.last_results
        for h in (rs.hits if rs else []):
            if h.name == name or h.path == name:
                return h.path
        p = Path(name).expanduser()
        return str(p) if p.is_file() else None

    async def run(self, ctx, intent: Intent) -> str:
        question = str(intent.args.get("query") or "").strip()
        if intent.args.get("file") and not question:
            return _("ask.type_question_after_colon_about_how",
                     name=intent.args["file"])
        target = self._target_file(ctx, intent.args.get("file"))
        if target:
            ctx.status(_("common.reading", name=Path(target).name))
            answer, hits = await ctx.intelligence.ask(question, paths=[target])
            if hits:
                return CommandResult(answer or _("ask.cant_put_together_answer_ai_2"),
                                     {"question": question, "answer": answer, "file": target})
        scan = await ctx.get_scan(intent.path)
        # come "cerca": senza una cartella nominata si risponde con tutto l'indice (la cartella di
        # lavoro non fa da confine); anche una cartella non indicizzata, se altre lo sono
        anything = bool(ctx.intelligence.index.stats()["documents"])
        everywhere = (intent.path is None and anything) or ctx.globally_indexed(scan.root)
        if not everywhere:
            question_text = await ctx.require_index(scan, lambda: self.run(ctx, intent), _("ask.answer"))
            if question_text:
                return question_text
        ctx.status(_("ask.searching_documents"))
        answer, hits = await ctx.intelligence.ask(question, None if everywhere else scan.root,
                                                  None if everywhere else [f.path for f in scan.files])
        if not hits:
            return _("ask.found_no_documents_relevant_question")
        lines = [answer or _("ask.cant_put_together_answer_ai")]
        lines.append("\n" + _("ask.sources"))
        for i, h in enumerate(hits, 1):
            d = h.doc or {}
            lines.append(f"  [{i}] {self.rel(h.path, scan.root)}" + (f" — {d.get('title')}" if d.get("title") else ""))
        return CommandResult("\n".join(lines), {"question": question, "answer": answer, "sources": [
            {"n": i, "path": h.path, "title": (h.doc or {}).get("title")} for i, h in enumerate(hits, 1)]})
