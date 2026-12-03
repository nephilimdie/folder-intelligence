"""Il piano di riordino: dove andrebbe ogni file, secondo il modo scelto. Nessun file si muove qui:
il piano si mostra, si corregge (file esclusi) e si applica solo dopo un sì (organizer.apply_plan)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from .. import organizer, vocab
from ..models import FileInfo
from .organize_method import OrganizeMethod


class OrganizePlanner:
    def __init__(self, date_of: Callable[[FileInfo], datetime]) -> None:
        self.date_of = date_of   # la data del documento se è nota (fattura di marzo), altrimenti del file

    def plan(self, files: list[FileInfo], root: Path, method: OrganizeMethod) -> organizer.Plan:
        if method == OrganizeMethod.TYPE:
            return organizer.plan_organize(files, root)
        plan = organizer.Plan(kind="organize", root=str(root))
        reserved: set[Path] = set()
        for f in files:
            when = self.date_of(f)
            folder = root / f"{when.year}"
            if method == OrganizeMethod.YEAR_MONTH:
                folder = folder / f"{when.month:02d} {self.month(when.month)}"
            if f.path.parent == folder or folder in f.path.parents:
                continue   # già al suo posto
            if self._dated(f.path, root):
                plan.skipped.append(str(f.path))   # già dentro una cartella di anni: non lo rimescoliamo
                continue
            dst = organizer.unique_destination(folder / f.name, reserved)
            reserved.add(dst)
            plan.moves.append(organizer.Move(str(f.path), str(dst), folder.relative_to(root).as_posix()))
        return plan

    @staticmethod
    def month(number: int) -> str:
        names = [n for n in vocab.words("dates.month_names") if n]   # la lista parte da un segnaposto vuoto
        return names[number - 1].capitalize() if len(names) >= 12 else f"{number:02d}"

    @staticmethod
    def _dated(path: Path, root: Path) -> bool:
        try:
            first = path.relative_to(root).parts[0]
        except (ValueError, IndexError):
            return False
        return first.isdigit() and len(first) == 4 and len(path.relative_to(root).parts) > 1


def document_date(index: Any) -> Callable[[FileInfo], datetime]:
    """La data che conta per un file: quella del documento (dall'indice) o l'ultima modifica."""
    def date_of(f: FileInfo) -> datetime:
        doc = index.get(f.path) or {}
        meta = doc.get("metadata") or {}
        raw = (meta.get("fields") or {}).get("date") or meta.get("date")
        if raw:
            try:
                return datetime.fromisoformat(str(raw)[:10])
            except ValueError:
                pass
        return datetime.fromtimestamp(f.modified)
    return date_of
