"""Comandi da terminale del banco: `--bench-init CARTELLA` e `--bench CARTELLA`."""

from __future__ import annotations

import asyncio
from pathlib import Path

from ..i18n import _
from .bench_report import report
from .bench_repository import BenchRepository
from .bench_runner import BenchRunner
from .default_configs import default_configs


def bench_init(folder: str) -> int:
    repo = BenchRepository(Path(folder).expanduser())
    try:
        n = repo.write_template()
    except FileExistsError:
        print(_("bench_command.already_exists_add_right_answers_there", path=repo.path))
        return 1
    print(_("bench_command.created_files_write_right_answers_each", path=repo.path, n=n, folder=folder))
    return 0


def bench_run(folder: str, only: str | None = None) -> int:
    root = Path(folder).expanduser()
    repo = BenchRepository(root)
    if not repo.path.exists():
        print(_("bench_command.missing_create_bench_init", path=repo.path, folder=folder))
        return 1
    cases = [c for c in repo.cases() if c.labelled]
    if not cases:
        print(_("bench_command.no_files_right_answers", path=repo.path))
        return 1
    wanted = {n.strip() for n in only.split(",")} if only else None
    configs = [c for c in default_configs() if wanted is None or c.name in wanted]
    runner = BenchRunner(root, on_progress=lambda msg: print(f"  … {msg}", flush=True))
    results, skipped = asyncio.run(runner.run(cases, configs))
    print()
    print(report(results, skipped))
    return 0
