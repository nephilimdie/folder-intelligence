"""Interfaccia a riga di comando e chat interattiva."""

from __future__ import annotations

import argparse
import asyncio
import os
import signal
import sys
import threading
from pathlib import Path
from typing import Callable, NoReturn

from . import __version__, completion, exporter
from . import history as enc_history
from .assistant import Assistant
from .ai import (DEFAULT_EMBED_ENGINE, DEFAULT_EMBED_MODEL, DEFAULT_ENGINE, DEFAULT_VISION_ENGINE,
                 DEFAULT_VISION_MODEL, create_ai)
from .engines import ENGINES
from .classifier import DEFAULT_OLLAMA_MODEL, DEFAULT_OLLAMA_URL
from .i18n import SUPPORTED, N_, _, is_question, set_language, strip_question_marker
from .intents import Intent
from .mcp_memory import MODES, McpMemory
from .memory import create_memory

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.progress import (BarColumn, MofNCompleteColumn, Progress, SpinnerColumn,
                               TextColumn, TimeElapsedColumn)

    _console: Console | None = Console()
except ImportError:  # rich è opzionale
    _console = None


def out(text: str, style: str | None = None) -> None:
    if _console:
        _console.print(text, style=style, markup=False, highlight=False)
    else:
        print(text)


def status(msg: str) -> None:
    out(f"… {msg}", style="dim")


# --------------------------------------------------------------------- progress
PHASE_LABELS = {
    "scan": N_("cli.finding_files"),
    "hash": N_("cli.comparing_contents"),
    "hash_full": N_("cli.full_verification"),
    "classify": N_("cli.classifying"),
    "analyze": N_("cli.reading_text"),
    "enrich": N_("cli.understanding_ai"),
    "fingerprint": N_("cli.photo_fingerprints"),
    "compare": N_("cli.comparing"),
}


def _short(detail: str, width: int = 38) -> str:
    return detail if len(detail) <= width else "…" + detail[-(width - 1):]


class ProgressDisplay:
    """Mostra l'avanzamento delle fasi lunghe. Thread-safe (la scansione gira in un thread)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._progress = None
        self._tasks: dict[str, int] = {}
        self._last_plain = ""

    def __enter__(self) -> "ProgressDisplay":
        if _console and _console.is_terminal:
            self._progress = Progress(
                SpinnerColumn(),
                TextColumn("{task.description:<26}"),
                BarColumn(bar_width=28),
                MofNCompleteColumn(),
                TextColumn("[dim]{task.fields[detail]}"),
                TimeElapsedColumn(),
                console=_console,
                transient=True,
            )
            self._progress.start()
        return self

    def __exit__(self, *exc) -> None:
        if self._progress:
            self._progress.stop()
        elif self._last_plain:
            sys.stderr.write("\r" + " " * len(self._last_plain) + "\r")
            sys.stderr.flush()
        self._progress = None
        self._tasks.clear()
        self._last_plain = ""

    def __call__(self, phase: str, done: int, total: int | None, detail: str = "") -> None:
        label = _(PHASE_LABELS.get(phase, phase))
        with self._lock:
            if self._progress is not None:
                if phase not in self._tasks:
                    # completa le fasi precedenti rimaste "aperte"
                    for tid in self._tasks.values():
                        t = self._progress.tasks[tid]
                        if t.total is None:
                            self._progress.update(tid, total=t.completed)
                    self._tasks[phase] = self._progress.add_task(label, total=total, detail="")
                self._progress.update(self._tasks[phase], completed=done, total=total,
                                      detail=_short(Path(detail).name if phase != "scan" else detail))
            elif sys.stderr.isatty():
                line = f"{label}: {done}" + (f"/{total}" if total else "") + f"  {_short(detail)}"
                pad = " " * max(0, len(self._last_plain) - len(line))
                sys.stderr.write("\r" + line + pad)
                sys.stderr.flush()
                self._last_plain = line


# ----------------------------------------------------------------------- input
class LineReader:
    """Legge una riga con autocompletamento (Tab) e storico (↑/↓) persistente."""

    def __init__(self, get_cwd: Callable[[], Path]) -> None:
        self.get_cwd = get_cwd
        self.session = None
        self._readline = None
        if not sys.stdin.isatty():
            return
        try:
            self._init_prompt_toolkit()
        except ImportError:
            self._init_readline()

    def _init_prompt_toolkit(self) -> None:
        from prompt_toolkit import PromptSession
        from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
        self.session = PromptSession(
            history=enc_history.prompt_toolkit_history(),
            completer=completion.prompt_toolkit_completer(self.get_cwd),
            auto_suggest=AutoSuggestFromHistory(),
            complete_while_typing=False,  # menu con Tab; i suggerimenti grigi da storico restano
            enable_history_search=False,  # ↑/↓ scorrono tutto lo storico
        )

    def _init_readline(self) -> None:
        try:
            import readline
        except ImportError:
            return
        self._readline = readline
        for entry in enc_history.load():
            readline.add_history(entry)
        readline.set_history_length(1000)
        readline.set_completer_delims("")  # riceviamo tutta la riga fino al cursore
        matches: list[str] = []

        def _complete(text: str, state: int):
            nonlocal matches
            if state == 0:
                matches = [text[: len(text) + c.start] + c.text
                           for c in completion.complete(text, self.get_cwd())]
            return matches[state] if state < len(matches) else None

        readline.set_completer(_complete)
        if "libedit" in (readline.__doc__ or "") or getattr(readline, "backend", "") == "editline":
            readline.parse_and_bind("bind ^I rl_complete")
        else:
            readline.parse_and_bind("tab: complete")

    async def read(self, prompt: str) -> str:
        if self.session is not None:
            return await self.session.prompt_async(prompt)
        loop = asyncio.get_running_loop()
        line = await loop.run_in_executor(None, input, prompt)
        if self._readline is not None and line.strip():
            enc_history.append(line)
        return line


# ------------------------------------------------------------------------- CLI
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="folder-intelligence",
        description=_("cli.folderintelligence_find_duplicates_organize_folders_local"),
    )
    p.add_argument("directory", nargs="?", default="~/Downloads", help=_("cli.folder_analyze_default_downloads"))
    p.add_argument("-i", "--interactive", action="store_true", help=_("cli.interactive_chat_default_when_no_other"))
    p.add_argument("--lang", choices=SUPPORTED, default=None,
                   help=_("cli.language_interface_answers_default_macos_language"))
    p.add_argument("--full-scan", action="store_true", help=_("cli.classify_files_rules_ai"))
    p.add_argument("--duplicates", action="store_true", help=_("cli.list_duplicates"))
    p.add_argument("--dedupe", action="store_true", help=_("cli.move_duplicate_copies_trash_dry_run"))
    p.add_argument("--organize", action="store_true", help=_("cli.organize_into_folders_category_dry_run"))
    p.add_argument("--target", help=_("cli.destination_folder_organize"))
    p.add_argument("--apply", action="store_true", help=_("cli.actually_run_dedupe_organize"))
    p.add_argument("--history", action="store_true", help=_("cli.show_audit_file_changes"))
    p.add_argument("--undo", nargs="?", const="last", metavar="ID",
                   help=_("cli.undo_last_operation_given_one_id"))
    p.add_argument("--index", action="store_true", help=_("cli.read_understand_content_files_index"))
    p.add_argument("--search", metavar=_("cli.text"), help=_("cli.search_name_content_meaning"))
    p.add_argument("--ask", metavar=_("cli.question"), help=_("cli.question_about_content_indexed_documents"))
    p.add_argument("--export", choices=exporter.FORMATS, help=_("cli.export_report_json_md_csv"))
    p.add_argument("-o", "--output", help=_("cli.output_file_export"))
    p.add_argument("--classic", action="store_true", help=_("cli.simple_chat_without_activity_panel"))
    p.add_argument("--no-mouse", action="store_true",
                   help=_("cli.dont_capture_mouse_native_text"))
    p.add_argument("--serve", action="store_true", help=_("cli.start_local_http_api_mac_app"))
    p.add_argument("--app", action="store_true", help=argparse.SUPPRESS)   # motore dell'app Mac (stdin/stdout)
    p.add_argument("--install-background", action="store_true",
                   help=_("cli.install_service_completes_indexing_when_mac"))
    p.add_argument("--uninstall-background", action="store_true", help=_("cli.remove_background_service"))
    p.add_argument("--background-status", action="store_true", help=_("cli.background_service_status"))
    p.add_argument("--background", action="store_true", help=argparse.SUPPRESS)  # lanciato da launchd
    p.add_argument("--host", default="127.0.0.1", help=_("cli.api_host_default_127_0_0"))
    p.add_argument("--port", type=int, default=8765, help=_("cli.api_port_default_8765"))
    p.add_argument("--memory", default="json", choices=["json", "inmemory", "lightrag"], help=_("cli.memory_backend"))
    p.add_argument("--no-ai", action="store_true", help=_("cli.dont_use_local_ai"))
    p.add_argument("--model", default=None,
                   help=_("cli.text_model_ollama_name_qwen2_5", model=DEFAULT_OLLAMA_MODEL))
    engines = ["auto", *ENGINES]
    p.add_argument("--engine", choices=engines, default=DEFAULT_ENGINE,
                   help=_("cli.ai_engine_text_router_auto_llama"))
    p.add_argument("--vision-engine", choices=engines, default=DEFAULT_VISION_ENGINE,
                   help=_("cli.engine_images_auto_ollama"))
    p.add_argument("--embed-engine", choices=engines, default=DEFAULT_EMBED_ENGINE,
                   help=_("cli.engine_semantic_search_embeddings_auto_same"))
    p.add_argument("--router", choices=["ai", "rules"], default=None,
                   help=_("cli.how_interpret_requests_ai_default_command"))
    p.add_argument("--router-model", default=None,
                   help=_("cli.model_used_interpret_requests_default_model"))
    p.add_argument("--vision-model", default=None,
                   help=_("cli.image_model_default", model=DEFAULT_VISION_MODEL))
    p.add_argument("--embed-model", default=None,
                   help=_("cli.embedding_model_default", model=DEFAULT_EMBED_MODEL))
    p.add_argument("--no-vision", action="store_true", help=_("cli.dont_use_vision_model_faster"))
    p.add_argument("--bench-init", metavar=_("cli.folder"),
                   help=_("cli.test_bench_create_bench_json_folder"))
    p.add_argument("--bench", metavar=_("cli.folder"),
                   help=_("cli.test_bench_compare_ocr_models_files"))
    p.add_argument("--bench-configs", metavar=_("cli.names"),
                   help=_("cli.only_these_combinations_comma_separated_prima"))
    p.add_argument("--index-limit", type=int, default=0,
                   help=_("cli.maximum_files_analyzed_per_index_0"))
    p.add_argument("--mcp-mode", choices=MODES, default=None,
                   help=_("cli.what_record_mcp_memory_sealed_default"))
    p.add_argument("--ollama-url", default=DEFAULT_OLLAMA_URL)
    p.add_argument("--ai-limit", type=int, default=50, help=_("cli.maximum_files_read_ai_per_scan"))
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def build_ai(args: argparse.Namespace):
    return create_ai(engine=args.engine, vision_engine=args.vision_engine, embed_engine=args.embed_engine,
                     model=args.model, vision_model=args.vision_model, embed_model=args.embed_model,
                     ollama_url=args.ollama_url)


async def ai_state_line(ai) -> str:
    if not ai:
        return _("cli.off")
    if await ai.is_available():
        return _("cli.text_2", summary=ai.summary())
    return _("cli.not_available", model=ai.model, engine=ai.engine_of("text"),
             why=ai.why_unavailable("text"))


def make_assistant(args: argparse.Namespace, progress: ProgressDisplay) -> Assistant:
    ai = None if args.no_ai else build_ai(args)
    return Assistant(
        args.directory, memory=create_memory(args.memory), ollama=ai,
        use_ai=not args.no_ai, ai_limit=args.ai_limit, status=status,
        source="cli", progress=progress, use_vision=not args.no_vision,
        index_limit=args.index_limit or None, mcp=McpMemory(args.mcp_mode),
        router_model=args.router_model, router_mode=args.router,
    )


async def run_batch(args: argparse.Namespace, assistant: Assistant, progress: ProgressDisplay) -> int:
    if args.history:
        out(await assistant.do_history(Intent("history")))
        return 0
    if args.undo:
        ref = None if args.undo == "last" else args.undo
        out(await assistant.do_undo(Intent("undo", args={"ref": ref} if ref else {})))
        return 0

    with progress:
        summary = await assistant.do_scan(Intent("scan"))
    out(summary)
    if args.full_scan:
        out("")
        with progress:
            reply = await assistant.do_classify(Intent("classify"))
        out(reply)
    if args.duplicates:
        out("")
        with progress:
            reply = await assistant.do_duplicates(Intent("duplicates"))
        out(reply)
    if args.index:
        out("")
        with progress:
            reply = await assistant.do_index(Intent("index"))
        out(reply)
    if args.search:
        out("")
        out(await assistant.do_search(Intent("search", args={"query": args.search})))
    if args.ask:
        out("")
        out(await assistant.do_ask(Intent("ask", args={"query": args.ask})))
    for flag, kind in ((args.dedupe, "dedupe"), (args.organize, "organize")):
        if not flag:
            continue
        intent = Intent(kind, target=Path(args.target) if args.target and kind == "organize" else None)
        out("")
        with progress:
            reply = await assistant.dispatch(intent)
        out(split_question(reply)[0])
        if assistant.pending:
            if args.apply:
                out(await assistant.do_confirm(Intent("confirm")))
            else:
                assistant.pending = None
                out(_("cli.dry_run_add_apply_run"), style="yellow")
    if args.export:
        with progress:
            scan = await assistant.get_scan()
            await assistant.get_duplicates(scan)
            await assistant.ensure_classified(scan)
        path = exporter.export(scan, args.export, Path(args.output) if args.output else None)
        out("\n" + _("common.report_saved", path=path))
    return 0


async def header_lines(assistant: Assistant) -> list:
    """Intestazione della chat a pannelli: una riga di identità, poi solo ciò che serve.

    Cifratura e memoria MCP compaiono solo se qualcosa non va; al posto dei dettagli tecnici,
    tre richieste d'esempio adatte alla cartella aperta."""
    from . import crypto
    from .tui import short_path

    ai = assistant.ai
    ai_ok = bool(ai) and await ai.is_available()
    ai_label = (_("cli.ai", model=ai.model) if ai_ok else _("cli.ai_off") if not ai else _("cli.ai_unavailable"))
    lines: list = [f"folderIntelligence {__version__}  ·  {short_path(assistant.directory)}  ·  {ai_label}"]
    if ai and not ai_ok:
        lines.append(("warn", _("cli.local_ai_isnt_responding_basic",
                                why=ai.why_unavailable("text"))))
    try:
        crypto.master_key()
    except Exception as e:  # noqa: BLE001
        lines.append(("err", _("cli.encryption_not_available", error=e)))
    mcp = assistant.mcp
    if mcp.mode != "off" and not await mcp.available():
        lines.append(("warn", _("cli.mcp_memory_not_reachable_file_understanding")))
    from . import background

    done_while_away = background.take_report()
    if done_while_away:
        lines.append(("info", _("cli.while_werent_using_app_understood", n=done_while_away)))
    indexed = assistant.intelligence.index.stats(assistant.directory)["documents"]
    starters = ([_("cli.search_hotel_receipt"), _("common.find_duplicates"), _("common.what_do_have_do")] if indexed
                else [_("common.index_folder"), _("common.find_duplicates"), _("common.show_me_10_largest_files")])
    lines.append("")
    lines.append(("info", _("cli.write_wayd_talk_example")))
    lines += [("starter", f"  › {s}") for s in starters]
    lines.append(("muted", _("cli.help_lists_everything_long_operations_continue")))
    return lines


async def run_tui(assistant: Assistant, mouse: bool = True) -> int:
    from .jobs import JobManager
    from .tui import ChatTUI

    assistant.progress = None
    assistant.status = lambda _m: None
    ui = ChatTUI(assistant, JobManager(), await header_lines(assistant), mouse=mouse)
    return await ui.run()


async def run_chat(assistant: Assistant, progress: ProgressDisplay) -> int:
    ai_state = await ai_state_line(assistant.ai)
    from . import crypto

    try:
        crypto.master_key()
        sec = _("cli.app_data_encrypted_aes_256_gcm", where=crypto.key_location())
    except Exception as e:  # noqa: BLE001
        sec = _("cli.encryption_not_available_2", error=e)
    mcp = assistant.mcp
    if mcp.mode == "off":
        mcp_state = _("cli.off")
    else:
        reach = _("cli.reachable") if await mcp.available() else _("cli.not_reachable")
        mcp_state = f"{mcp.mode} ({reach})"
    header = (_("cli.folder_2", dir=assistant.directory) + "\n" + _("cli.local_ai", state=ai_state)
              + f"\n{sec}\n" + _("cli.mcp_memory", state=mcp_state) + "\n\n"
              + _("cli.type_help_commands_exit_quit") + "\n"
              + _("cli.tab_complete_folders_commands_previous_commands"))
    if _console:
        _console.print(Panel(header, title="🤖 folderIntelligence", border_style="cyan"))
    else:
        print("=" * 60 + "\n🤖 folderIntelligence\n" + header + "\n" + "=" * 60)

    reader = LineReader(lambda: assistant.directory)
    interactive = reader.session is not None  # terminale vero con prompt_toolkit
    while True:
        try:
            text = (await reader.read("\n" + _("common.text"))).strip()
        except (EOFError, KeyboardInterrupt):
            out("\n" + _("common.see_soon"))
            return 0
        if not text:
            continue
        reply = await execute(assistant, progress, text)
        # conferme sì/no: selettore con le frecce invece di dover scrivere
        while interactive and assistant.pending and not _is_exit(reply):
            body, question = split_question(reply)
            show(body)
            answer = await ask_confirmation(assistant, question)
            reply = await execute(assistant, progress, "sì" if answer else "no")
        show(reply)
        if _is_exit(reply):
            return 0


def _is_exit(reply: str) -> bool:
    return getattr(reply, "data", {}).get("command") == "exit"


def show(reply: str) -> None:
    if reply:
        out("")
        out(reply, style="cyan")


def split_question(reply: str) -> tuple[str, str]:
    """Separa il testo dalla domanda finale ('… Confermi? (sì/no) …') da mostrare nel selettore."""
    lines = reply.rstrip().splitlines()
    for i in range(len(lines) - 1, -1, -1):
        if is_question(lines[i]):
            body = "\n".join(lines[:i]).rstrip()
            return body, strip_question_marker(lines[i])
    return reply, _("common.confirm")


def confirmation_options(kind: str) -> list[tuple[bool, str]]:
    """Etichette del selettore sì/no (condivise con l'interfaccia a pannelli)."""
    if kind == "index":
        return [(True, _("cli.yes_read_files")), (False, _("cli.no_not_now"))]
    if kind == "dedupe":
        return [(True, _("cli.yes_move_trash")), (False, _("cli.no_cancel"))]
    if kind == "organize":
        return [(True, _("cli.yes_organize")), (False, _("cli.no_cancel"))]
    return [(True, _("cli.yes_go_ahead")), (False, _("common.no"))]


async def ask_confirmation(assistant: Assistant, question: str) -> bool:
    from .assistant import PendingAction
    from .selector import select

    pending = assistant.pending
    if isinstance(pending, PendingAction):
        options = confirmation_options(pending.kind)
        default = 0
    else:  # modifiche ai file: il default è "No" per sicurezza
        options = confirmation_options(getattr(pending, "kind", ""))
        default = 1
    out("")
    try:
        choice = await select(question, options, default)
    except (KeyboardInterrupt, EOFError):
        choice = None
    return bool(choice)


async def execute(assistant: Assistant, progress: ProgressDisplay, text: str) -> str:
    """Esegue un comando con barra di avanzamento e Ctrl+C a due livelli."""
    loop = asyncio.get_running_loop()
    task = asyncio.ensure_future(assistant.handle(text))

    def on_sigint() -> None:
        if assistant.cancel.is_set():
            task.cancel()  # secondo Ctrl+C: interrompi subito
            return
        assistant.cancel.set()
        # se l'operazione è bloccata (es. file iCloud) non risponde al flag: forza dopo 2s
        loop.call_later(2.0, lambda: task.done() or task.cancel())

    try:
        loop.add_signal_handler(signal.SIGINT, on_sigint)
    except (NotImplementedError, RuntimeError):
        pass
    try:
        with progress:
            return await task
    except (asyncio.CancelledError, KeyboardInterrupt):
        return _("common.interrupted_no_file_was_modified")
    finally:
        try:
            loop.remove_signal_handler(signal.SIGINT)
        except (NotImplementedError, RuntimeError):
            pass


def shutdown(code: int) -> NoReturn:
    """Chiusura pulita: salva i dati cifrati, pulisce i temporanei, esce senza stacktrace.

    Usa os._exit per non attendere eventuali thread bloccati su file iCloud/rete
    (sono daemon e senza effetti collaterali: le scritture importanti sono già su disco).
    """
    try:
        from .index import flush_all
        from .intelligence import cleanup_temp

        flush_all()
        cleanup_temp()
    except Exception:
        pass
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass
    os._exit(code)


def main(argv: list[str] | None = None) -> int:
    try:
        code = _main(argv)
    except KeyboardInterrupt:
        out("\n" + _("common.see_soon"))
        code = 130
    except Exception as e:  # errore inatteso: messaggio chiaro, niente traceback
        out("\n" + _("cli.unexpected_error", error=e), style="red")
        if os.environ.get("FI_DEBUG"):
            import traceback

            traceback.print_exc()
        else:
            out("   " + _("cli.run_fi_debug_1_technical_details"), style="dim")
        code = 1
    shutdown(code)


def background_command(args: argparse.Namespace) -> int:
    from . import background

    if args.background:
        try:
            # launchctl ferma il servizio con SIGTERM: si esce "puliti", così atexit salva l'indice cifrato
            signal.signal(signal.SIGTERM, lambda *_args: sys.exit(0))
            return asyncio.run(background.run_service())
        except KeyboardInterrupt:
            return 0
    if args.uninstall_background:
        removed = background.uninstall()
        out(_("cli.background_service_removed") if removed else _("cli.background_service_was_not_installed"))
        return 0
    if args.install_background:
        try:
            path = background.install()
        except Exception as e:  # noqa: BLE001
            out(_("cli.installation_failed", error=e), style="red")
            return 1
        out(_("cli.background_service_installed", path=path))
        out(_("cli.completes_understanding_files_when_mac_charging",
              n=int(background.idle_minutes_required())))
        return 0
    st = background.status()
    out(_("cli.background_service_files_completed_so_far",
          state=_("common.active") if st["running"] else _("cli.installed_waiting") if st["loaded"]
          else _("cli.not_installed"), n=st["total_completed"], last=st["last_run"] or "—"))
    return 0


def _main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    # la lingua serve già per i testi di --help: la leggiamo prima di costruire il parser
    for i, a in enumerate(argv):
        if a == "--lang" and i + 1 < len(argv):
            set_language(argv[i + 1])
        elif a.startswith("--lang="):
            set_language(a.split("=", 1)[1])
    args = build_parser().parse_args(argv)

    if args.background or args.install_background or args.uninstall_background or args.background_status:
        return background_command(args)
    if args.bench_init or args.bench:
        from .bench import bench_init, bench_run

        return bench_init(args.bench_init) if args.bench_init else bench_run(args.bench, args.bench_configs)

    if args.app:   # l'app Mac: prende il lucchetto dell'indice da sé, avvisando l'app se deve aspettare
        from .app_engine import run as run_app

        return run_app(args)

    # un solo processo alla volta scrive l'indice cifrato: se il servizio in background sta
    # lavorando, gli chiediamo di salvare e aspettiamo qualche secondo
    from .locks import IndexLock

    # lo storico legge solo il registro delle operazioni: non serve l'indice (né aspettare la chat)
    if not args.history:
        IndexLock().acquire(blocking=True, on_wait=lambda: out(
            _("cli.background_service_saving_its_work_one"), style="dim"))

    if args.serve:
        from .api import serve

        if args.mcp_mode:
            os.environ["FI_MCP_MODE"] = args.mcp_mode
        return serve(args.host, args.port, ai=None if args.no_ai else build_ai(args),
                     memory=args.memory, use_vision=not args.no_vision)

    directory = Path(args.directory).expanduser()
    if not directory.is_dir() and not (args.undo or args.history):
        out(_("cli.folder_does_not_exist", path=directory), style="red")
        return 2
    progress = ProgressDisplay()
    assistant = make_assistant(args, progress)

    batch = any([args.full_scan, args.duplicates, args.dedupe, args.organize, args.export,
                 args.undo, args.history, args.index, args.search, args.ask])
    if batch and not args.interactive:
        return asyncio.run(run_batch(args, assistant, progress))
    if not args.classic and sys.stdin.isatty() and sys.stdout.isatty():
        mouse = not args.no_mouse and os.environ.get("FI_MOUSE", "1") != "0"
        return asyncio.run(run_tui(assistant, mouse))
    return asyncio.run(run_chat(assistant, progress))


if __name__ == "__main__":
    sys.exit(main())
