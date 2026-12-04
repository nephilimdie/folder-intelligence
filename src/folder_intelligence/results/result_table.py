"""La tabella dei file trovati, costruita sul loro contenuto: per ogni file una breve spiegazione
(sotto il nome) e le colonne che servono a quel tipo di file (vedi `TableLayout`). Le colonne che
resterebbero vuote non si mostrano; gli importi hanno il totale."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from ..i18n import N_, _
from .hit import Hit
from .table_layout import FileFacts, TableLayout, choose

ABOUT_CHARS = 160
NUMERIC = {"amount", "duration", "size", "pages", "pixels"}
LABELS = {"kind": N_("table.kind"), "issuer": N_("table.issuer"), "date": N_("table.date"),
          "amount": N_("table.amount"), "taken": N_("table.taken"), "camera": N_("table.camera"),
          "pixels": N_("table.pixels"), "duration": N_("table.duration"), "folder": N_("table.folder"),
          "modified": N_("table.modified"), "size": N_("table.size"), "pages": N_("table.pages")}


class ResultTable:
    @staticmethod
    def of(hits: list[Hit], index: Any, query: str = "") -> dict[str, Any]:
        facts = {h.path: FileFacts.of(h.path, index.get(h.path)) for h in hits}
        layout = choose(list(facts.values()), sum(1 for h in hits[:20] if h.amount), query)
        rows: list[dict[str, Any]] = []   # in the hits' order (a list: paths are not JSON keys for the app)
        for h in hits:
            cells, sort = ResultTable._cells(layout, h, facts[h.path])
            rows.append({"path": h.path, "about": ResultTable.about(h), "cells": cells, "sort": sort})
        keys = [k for k in layout.columns if any(r["cells"].get(k) for r in rows)]
        columns = [{"key": k, "label": _(LABELS[k]), "numeric": k in NUMERIC or k in ("date", "taken", "modified")}
                   for k in keys]
        footer = {}
        amounts = [h.amount for h in hits if h.amount]
        if "amount" in keys and len(amounts) > 1:
            footer["amount"] = _("table.total", amount=ResultTable._money(sum(amounts)))
        return {"layout": layout.value, "columns": columns, "rows": rows, "footer": footer}

    @staticmethod
    def about(hit: Hit) -> str:
        """Una riga che dice cos'è: la descrizione dell'AI, altrimenti il passaggio trovato."""
        text = " ".join((hit.description or hit.snippet or "").replace("«", "").replace("»", "").split())
        if len(text) <= ABOUT_CHARS:
            return text
        cut = text[:ABOUT_CHARS]
        end = max(cut.rfind(". "), cut.rfind("; "))
        return cut[:end + 1] if end > 60 else cut.rsplit(" ", 1)[0] + "…"

    @staticmethod
    def _cells(layout: TableLayout, h: Hit, f: FileFacts) -> tuple[dict[str, str], dict[str, float]]:
        meta, cells, sort = f.meta, {}, {}
        fields = meta.get("fields") or {}
        when = h.when
        for key in layout.columns:
            if key == "kind" and f.kind:
                label = f.kind.replace("_", " ")
                cells[key] = _(f"kind_labels.{f.kind}") if f.kind in _KINDS else \
                    (label.upper() if len(label) <= 3 else label.capitalize())
            elif key == "issuer" and fields.get("issuer"):
                cells[key] = str(fields["issuer"])
            elif key in ("date", "taken", "modified"):
                stamp = (ResultTable._date(meta.get("ContentCreationDate")) if key == "taken" else None) or \
                        (datetime.fromtimestamp(h.mtime) if key == "modified" and h.mtime else when)
                if stamp and stamp.year > 1971:
                    cells[key], sort[key] = stamp.strftime("%d/%m/%Y"), stamp.timestamp()
            elif key == "amount" and h.amount:
                cells[key], sort[key] = ResultTable._money(h.amount), float(h.amount)
            elif key == "camera" and meta.get("AcquisitionModel"):
                cells[key] = str(meta["AcquisitionModel"])
            elif key == "pixels" and meta.get("PixelWidth") and meta.get("PixelHeight"):
                w, hgt = int(float(meta["PixelWidth"])), int(float(meta["PixelHeight"]))
                cells[key], sort[key] = f"{w}×{hgt}", float(w * hgt)
            elif key == "duration" and meta.get("DurationSeconds"):
                seconds = int(float(meta["DurationSeconds"]))
                cells[key], sort[key] = f"{seconds // 60}:{seconds % 60:02d}", float(seconds)
            elif key == "pages" and meta.get("NumberOfPages"):
                cells[key], sort[key] = str(meta["NumberOfPages"]), float(meta["NumberOfPages"])
            elif key == "folder":
                parts = h.path.split("/")[-3:-1]
                cells[key] = " › ".join(parts)
            elif key == "size" and h.size:
                cells[key], sort[key] = ResultTable._bytes(h.size), float(h.size)
        return cells, sort

    @staticmethod
    def _date(value: Any) -> datetime | None:
        try:
            return datetime.fromisoformat(str(value)[:19].replace(" ", "T")) if value else None
        except ValueError:
            return None

    @staticmethod
    def _money(value: float) -> str:
        whole = f"{value:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")
        return f"{whole} €"

    @staticmethod
    def _bytes(size: int) -> str:
        for unit in ("B", "KB", "MB", "GB"):
            if size < 1024 or unit == "GB":
                return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} GB"


_KINDS = {"bank_statement", "bill", "contract", "id_document", "invoice", "letter", "payslip", "receipt", "ticket"}
