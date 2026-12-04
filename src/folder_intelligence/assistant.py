"""Sessione conversazionale: il `ctx` che ogni comando riceve.

Contiene lo stato (cartella corrente, scansioni in cache, operazione in attesa di
conferma) e i servizi (motore AI, document intelligence, memoria, audit). Il
riconoscimento delle frasi e la logica dei singoli comandi stanno in `commands/`.
"""

from __future__ import annotations

import copy
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Awaitable, Callable

from . import organizer
from .ai import AIEngine
from .classifier import FileClassifier
from .commands import CommandRegistry, CommandResult, registry
from .i18n import _, is_question
from .intelligence import DocumentIntelligence
from .intents import Intent
from .mcp_memory import McpMemory
from .memory import MemoryStrategy, create_memory
from .models import ScanResult
from .scanner import compute_duplicates, scan_directory
from .threads import Cancelled, run_blocking


@dataclass
class PendingAction:
    """Azione in attesa di un sì/no dell'utente (es. 'vuoi che indicizzi la cartella?')."""

    kind: str
    run: Callable[[], Awaitable[str]]
    description: str = ""

    def __len__(self) -> int:
        return 0

    def __bool__(self) -> bool:  # senza questo len()==0 renderebbe l'azione "falsa"
        return True


INDEX_SECONDS = {"image": 0.3, "pdf": 0.3, "media": 0.5, "other": 0.1}   # passo veloce (l'AI lavora dopo)


class Assistant:
    def __init__(
        self,
        directory: str | Path,
        memory: MemoryStrategy | None = None,
        ollama: AIEngine | None = None,
        use_ai: bool = True,
        ai_limit: int = 50,
        status: Callable[[str], None] | None = None,
        source: str = "chat",
        progress: Callable[..., None] | None = None,
        scan_cache: dict[Path, ScanResult] | None = None,
        intelligence: DocumentIntelligence | None = None,
        use_vision: bool = True,
        index_limit: int | None = None,   # None = tutti i file
        commands: CommandRegistry | None = None,
        mcp: "McpMemory | None" = None,
        router_model: str | None = None,
        router_mode: str | None = None,
    ) -> None:
        self.directory = Path(directory).expanduser().resolve()
        self.memory = memory or create_memory("json")
        self.ai: AIEngine | None = ollama if use_ai else None
        self.ollama = self.ai  # compatibilità
        self.use_ai = use_ai
        self.ai_limit = ai_limit
        self.index_limit = index_limit
        self.status = status or (lambda _msg: None)
        self.notify: Callable[[str], None] | None = None  # messaggi intermedi (es. "ricerca pronta")
        # stato condiviso tra la sessione e le sue copie (fork) delle attività in background
        self.shared: dict[str, Any] = {"last_results": None, "result_sets": []}
        self.source = source
        self.progress = progress
        self.classifier = FileClassifier(self.ai)
        self.intelligence = intelligence or DocumentIntelligence(
            self.ai if isinstance(self.ai, AIEngine) else None, use_vision=use_vision)
        from . import folders

        folders.attach(self.intelligence.index)   # cartelle conosciute: completamento e nomi scritti
        self.registry = commands or registry()
        self.scans: dict[Path, ScanResult] = scan_cache if scan_cache is not None else {}
        self.pending: organizer.Plan | PendingAction | None = None
        self.history: list[dict[str, str]] = []
        self.cancel = threading.Event()
        self.mcp = mcp if mcp is not None else McpMemory()
        from .router import Router

        self.router = Router(self.registry, self.ai if use_ai else None, model=router_model,
                             mode=router_mode if use_ai else "rules")
        self.plan_rest: list[Intent] = []   # passi del piano che attendono una risposta sì/no

    # ------------------------------------------------------------- servizi ctx
    def resolve(self, path: Path | None) -> Path:
        if path is None:
            return self.directory
        p = path.expanduser()
        if not p.is_absolute():
            # dentro la cartella di lavoro, altrimenti una cartella conosciuta con quel nome ("Private")
            from . import folders

            inside = self.directory / p
            known = None if inside.exists() or len(p.parts) > 1 else folders.directory().resolve(str(p), self.directory)
            p = known or inside
        return p.resolve()

    _resolve = resolve  # compatibilità

    def blocking(self, fn: Callable[..., Any], *args: Any, timeout: float | None = None):
        """Esegue I/O bloccante in un thread daemon (mai bloccare la chat)."""
        return run_blocking(fn, *args, timeout=timeout)

    async def get_scan(self, path: Path | None = None, refresh: bool = False) -> ScanResult:
        """Scansione veloce (solo metadati), in cache per cartella."""
        root = self.resolve(path)
        if refresh or root not in self.scans:
            home = str(Path.home())
            shown = "~" + str(root)[len(home):] if str(root).startswith(home) else str(root)
            self.status(_("assistant.scanning", root=shown))
            scan = await run_blocking(scan_directory, root, False, self.progress, self.cancel)
            for f in scan.files:
                rule = self.classifier.rules.classify(f.path)
                f.category, f.description = rule["category"], rule["description"]
                f.confidence, f.source = rule["confidence"], rule["source"]
            self.scans[root] = scan
        return self.scans[root]

    async def get_duplicates(self, scan: ScanResult) -> ScanResult:
        """Calcola i duplicati solo quando servono (legge i file: può richiedere tempo)."""
        if not scan.duplicates_checked:
            self.status(_("assistant.comparing_contents_find_duplicates"))
            await run_blocking(compute_duplicates, scan, self.progress, self.cancel)
        return scan

    async def ensure_classified(self, scan: ScanResult) -> None:
        """Categorie: prima dall'indice dei contenuti, poi (se serve) AI sul testo."""
        if scan.classified:
            return
        indexed = self.intelligence.index.under(scan.root)
        todo = []
        for f in scan.files:
            doc = indexed.get(str(f.path))
            if doc and doc.get("category"):
                f.category = doc["category"]
                f.description = doc.get("description") or f.description
                f.confidence, f.source = 0.9, "index"
            else:
                todo.append(f)
        if todo and self.use_ai and self.ai and await self.ai.is_available():
            self.status(_("assistant.classifying_local_ai", model=self.ai.model))
            await self.classifier.classify_all(
                [f for f in todo if not f.cloud_only], use_ai=True, ai_limit=self.ai_limit,
                progress=self.progress)
        scan.classified = True

    async def require_index(self, scan: ScanResult, then: Callable[[], Awaitable[str]], why: str) -> str | None:
        """Se la cartella non è indicizzata chiede all'utente se farlo; con 'sì' indicizza e poi esegue `then`.

        Restituisce la domanda da mostrare, oppure None se l'indice c'è già.
        """
        if self.intelligence.index.stats(scan.root)["documents"]:
            return None
        from .intents import Intent

        local = [f for f in scan.files if not f.cloud_only]
        todo = sorted(local, key=lambda f: -f.modified)[: self.index_limit or None]
        if not todo:
            return _("assistant.there_are_no_files_readable_mac", root=scan.root)

        async def go() -> str:
            first = await self.dispatch(Intent("index", path=scan.root))
            return first + "\n\n" + await then()

        self.pending = PendingAction("index", go, _("assistant.index", root=scan.root))
        secs = 0.0
        for f in todo:
            ext = f.extension
            kind = ("image" if ext in {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".tif", ".tiff", ".gif"}
                    else "pdf" if ext == ".pdf" else "media" if ext in {".mp4", ".mov", ".m4v", ".mkv", ".avi"}
                    else "other")
            secs += INDEX_SECONDS[kind]
        secs /= 4  # quattro letture in parallelo
        eta = (_("assistant.about_hours", n=round(secs / 3600, 1)) if secs >= 5400
               else _("assistant.about_minutes", n=max(1, round(secs / 60))) if secs >= 90
               else _("assistant.less_than_minute_half"))
        of_total = _("assistant.text", total=len(local)) if len(local) > len(todo) else ""
        lines = [_("assistant.first_need_read_content_files", why=why, root=scan.root),
                 _("assistant.would_analyze_most_recent_files_everything",
                   n=len(todo), of_total=of_total, eta=eta)]
        if scan.cloud_only_count:
            lines.append(_("assistant.icloud_only_files_will_skipped", n=scan.cloud_only_count))
        lines.append("\n" + _("assistant.do_want_me_read_them_now"))
        return "\n".join(lines)

    async def sync_mcp(self, root: Path) -> str:
        """Registra la comprensione della cartella nella memoria MCP (secondo la modalità)."""
        if self.mcp.mode == "off":
            return ""
        index = self.intelligence.index
        docs = [d for d in (index.get(p) for p in index.under(root)) if d]
        res = await self.mcp.sync_folder(root, docs)
        if res["error"]:
            return _("assistant.mcp_memory_data_still_encrypted_local",
                     error=res["error"])
        what = (_("assistant.inventory_without_contents") if res["mode"] == "sealed"
                else _("assistant.entries_summaries_cleaned_personal_data", n=res["written"]))
        return _("assistant.mcp_memory_updated_namespace", what=what, ns=self.mcp.namespace)

    def skipped_note(self, scan: ScanResult) -> str:
        unread = [e for e in scan.errors if "timeout" in e]
        notes = []
        if scan.cloud_only_count:
            notes.append(_("assistant.icloud_only_files_not_checked", n=scan.cloud_only_count))
        if unread:
            notes.append(_("assistant.unreadable_files_locked_syncing_skipped", n=len(unread)))
        return ("\n" + "\n".join(notes)) if notes else ""

    def invalidate(self) -> None:
        self.scans.clear()

    @property
    def people(self):
        """Persone e animali nelle foto (servizio di dominio)."""
        return self.intelligence.people

    @property
    def last_results(self):
        """Ultima ricerca (results.ResultSet): filtri a parole, Finder, salvataggio."""
        return self.shared.get("last_results")

    @last_results.setter
    def last_results(self, value) -> None:
        """Una ricerca nuova si aggiunge alla pila dei risultati (le precedenti restano)."""
        self.shared["last_results"] = value
        sets = self.shared.setdefault("result_sets", [])
        if value is not None and not any(rs is value for rs in sets):
            sets.append(value)
            del sets[:-10]

    def fork(self, progress: Callable[..., None] | None = None,
             status: Callable[[str], None] | None = None) -> "Assistant":
        """Copia della sessione per un'attività in background: conferma, annullamento e
        avanzamento propri; cache delle scansioni, indice, AI e memoria condivisi."""
        child = copy.copy(self)
        child.pending = None
        child.plan_rest = []
        child.cancel = threading.Event()
        # cronologia condivisa: il router capisce i riferimenti ("e in Downloads?")
        child.progress = progress
        if status is not None:
            child.status = status
        return child

    def session(self) -> "Assistant":
        """Una conversazione a sé (una ricerca dell'app): ultima ricerca e domande proprie, così le
        richieste di seguito si riferiscono a lei; indice, AI e memoria restano condivisi."""
        child = self.fork()
        child.history = []
        child.shared = {"last_results": None, "result_sets": []}
        return child

    # --------------------------------------------------------------- dispatch
    async def handle(self, text: str) -> CommandResult:
        """Interpreta ed esegue una frase: il router (AI + regole) produce un piano di 1-4
        comandi, eseguiti in ordine. Restituisce testo (+ `.data` strutturati)."""
        self.cancel.clear()
        from . import owner

        text, name = owner.split_intro(text)  # "…, mi chiamo X": X è chi usa l'app, non da cercare
        if name:
            owner.remember(name)
        self.request_text = text   # la frase com'è stata scritta ("mio", "aggiornato" contano anche se l'AI li toglie)
        plan = await self.router.route(text, self)
        first = plan.steps[0].type if plan.steps else "chat"
        # una domanda sì/no vale solo per la risposta immediatamente successiva
        if self.pending is not None and isinstance(self.pending, PendingAction) \
                and first not in ("confirm", "cancel", "unknown"):
            self.pending = None
        if first not in ("confirm", "cancel"):
            self.plan_rest = []
        self.history.append({"role": "user", "content": text})

        if not plan.steps:
            reply = CommandResult(plan.reply, {"command": "chat"})
        else:
            rest = self.plan_rest if first == "confirm" else []
            if first == "cancel":
                self.plan_rest = []
            reply = await self.run_plan(plan.steps)
            if rest and self.pending is None and not reply.data.get("cancelled"):
                # la risposta "sì" ha sbloccato il piano: proseguiamo con i passi rimasti
                self.plan_rest = []
                more = await self.run_plan(rest, offset=1)
                reply = CommandResult(f"{reply}\n\n{more}",
                                      {**more.data, "before": reply.data})
        reply.data["route"] = plan.to_dict()
        self.history.append({"role": "assistant", "content": reply})
        return reply

    async def run_plan(self, steps: list[Intent], offset: int = 0) -> CommandResult:
        """Esegue i passi in ordine nello stesso contesto. Si ferma se un passo fallisce, viene
        interrotto o chiede una conferma (i passi restanti ripartono dopo il 'sì')."""
        from .router import describe_step

        if len(steps) == 1 and not offset:
            return await self.run_intent(steps[0])
        labels = [describe_step(s, self.registry) for s in steps]
        out: list[str] = []
        if not offset:
            out.append(_("assistant.will_do_order") + "\n" + "\n".join(f"  {i}. {lbl}" for i, lbl in enumerate(labels, 1)))
        results: list[dict[str, Any]] = []
        for i, step in enumerate(steps):
            if self.cancel.is_set():
                break
            n = f"{i + 1}/{len(steps)}" if not offset else "→"
            self.status(_("assistant.step", n=n, label=labels[i]))
            res = await self.run_intent(step)
            out.append(f"── {n} · {labels[i]}\n{res}")
            results.append(res.data)
            if res.data.get("cancelled") or res.data.get("error"):
                if i < len(steps) - 1:
                    out.append(_("assistant.stopping_here_following_steps_were_not"))
                break
            if self.pending is not None and i < len(steps) - 1:
                self.plan_rest = steps[i + 1:]
                note = _("assistant.after_answer_will_continue", steps=", ".join(labels[i + 1:]))
                # la domanda (sì/no) deve restare l'ultima riga: la nota va subito prima
                lines = out[-1].splitlines()
                q = max((k for k, line in enumerate(lines) if is_question(line)), default=len(lines))
                out[-1] = "\n".join(lines[:q] + [note] + lines[q:])
                break
        data: dict[str, Any] = {"command": "plan", "steps": results}
        if results:
            data["last"] = results[-1]
            if results[-1].get("cancelled"):
                data["cancelled"] = True
        return CommandResult("\n\n".join(out), data)

    async def run_intent(self, intent: Intent) -> CommandResult:
        """Esegue un comando già interpretato (usato anche dalle API), con errori gestiti."""
        from . import step_confirmation

        if step_confirmation.needs_confirmation(intent):  # azione proposta dall'AI: prima il tuo sì
            return step_confirmation.ask(self, intent)
        self.cancel.clear()
        try:
            reply = await self.dispatch(intent)
        except Cancelled:
            reply = CommandResult(_("common.interrupted_no_file_was_modified"), {"cancelled": True})
        except NotADirectoryError as e:
            reply = CommandResult(str(e), {"error": "not_a_directory"})
        except PermissionError as e:
            reply = CommandResult(
                _("assistant.permission_denied_macos_grant_full_disk", what=e.filename or e), {"error": "permission_denied"})
        return reply

    def globally_indexed(self, root: Path) -> bool:
        """True se `root` non è indicizzata ma altre cartelle sì (ricerca/domande su tutto l'indice)."""
        index = self.intelligence.index
        return not index.stats(root)["documents"] and bool(index.stats()["documents"])

    async def dispatch(self, intent: Intent, text: str = "") -> CommandResult:
        cmd = self.registry.get(intent.type) or self.registry.get("unknown")
        # "indicizza Documents" e poi "cerca …": la cartella indicata diventa quella di lavoro
        if intent.path is not None and cmd is not None and cmd.needs_folder:
            folder = self.resolve(intent.path)
            if folder.is_dir():
                self.directory = folder
        res = await cmd.run(self, intent)  # type: ignore[union-attr]
        if not isinstance(res, CommandResult):
            res = CommandResult(str(res))
        res.data.setdefault("command", cmd.name)  # type: ignore[union-attr]
        return res

    def __getattr__(self, name: str):
        """Compatibilità: `assistant.do_scan(intent)` → comando `scan`."""
        if name.startswith("do_"):
            cmd_name = name[3:]

            async def call(intent: Intent | None = None) -> str:
                intent = intent or Intent(cmd_name)
                if intent.type != cmd_name:
                    intent = Intent(cmd_name, intent.path, intent.target, intent.args)
                return await self.dispatch(intent)

            return call
        raise AttributeError(name)
