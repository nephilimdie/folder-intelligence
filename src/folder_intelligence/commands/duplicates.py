import re
import time

from ..i18n import N_, _
from ..intents import Intent
from ..models import format_size
from .. import results
from .base import Command, CommandResult

DUP_WORDS = ("duplicat", "doppion", "copie", "uguali", "ripetut", "duplicate", "dupes", "copies", "identical")
# "cancella tutto" / "eliminali" valgono come dedupe solo se la frase non dice altro
# (es. "cancella tutti i file pdf" NON deve diventare "cancella i duplicati")
_BARE_DELETE = re.compile(r"(cancella|elimina|rimuovi|butta|cestina)(li|le)?"
                          r"( (pure|tutto|tutti|tutte|quelli|quelle|via))*"
                          r"|(delete|remove|trash|bin) (them|them all|all|all of them|everything)")
MAX_SCAN_AGE = 120  # s: oltre, i file potrebbero essere cambiati dal Finder → riscansione


async def fresh_scan(ctx, path):
    scan = await ctx.get_scan(path)
    if time.time() - getattr(scan, "created", time.time()) > MAX_SCAN_AGE:
        scan = await ctx.get_scan(path, refresh=True)
    return scan


async def duplicates_scan(ctx, path):
    """Cartella nominata → solo lì; altrimenti ovunque (Downloads, Scrivania, Documenti, iCloud…)."""
    if path is not None:
        scan = await fresh_scan(ctx, path)
        await ctx.get_duplicates(scan)
        return scan
    from ..duplicate_scope import everywhere

    return await everywhere(ctx)


def _versions_lines(scan, rel) -> list[str]:
    """Stesso nome, contenuto diverso: si mostrano per decidere, non si propongono per il Cestino."""
    from datetime import datetime

    from ..versions import find_versions

    digests = {f.path: g.sha256 for g in scan.duplicates for f in g.files}
    groups = find_versions(scan.files, digests)
    if not groups:
        return []
    lines = ["\n" + _("📑 {n} file con più versioni (stesso nome, contenuto diverso — non le tocco, decidi tu):",
                      n=len(groups))]
    for g in groups[:8]:
        lines.append(f"  • {g.name}")
        for k, f in enumerate(g.files[:4]):
            when = datetime.fromtimestamp(f.modified).strftime("%d/%m/%Y")
            mark = _("più recente") if k == 0 else ""
            lines.append(f"      {when}  {format_size(f.size_bytes):>9}  {rel(f.path)}" + (f"  ← {mark}" if mark else ""))
    if len(groups) > 8:
        lines.append(_("  … e altri {n}", n=len(groups) - 8))
    return lines


def _note(g, f) -> str:
    return "  " + _("(hardlink/clone APFS: non occupa spazio in più)") if g.shares_storage(f) else ""


class DuplicatesCommand(Command):
    name = "duplicates"
    group = "analisi"
    description = N_("Trova i file duplicati (stesso contenuto)")
    examples = (N_("trovami i duplicati"), N_("ci sono doppioni nella cartella Downloads?"))
    keywords = DUP_WORDS
    priority = 31

    async def run(self, ctx, intent: Intent) -> str:
        scan = await duplicates_scan(ctx, intent.path)
        where = scan.root if intent.path is not None else _("Downloads, Scrivania, Documenti, iCloud Drive e "
                                                             "cartelle sorvegliate")
        data = {"root": str(scan.root), "groups": [g.to_dict() for g in scan.duplicates],
                "wasted_bytes": scan.wasted_bytes, "skipped": [e for e in scan.errors if "timeout" in e][:50],
                "cloud_only_files": scan.cloud_only_count}
        if not scan.duplicates:
            return CommandResult(_("Nessun file duplicato in {root}. ✅", root=where) + ctx.skipped_note(scan)
                                 + "\n".join(_versions_lines(scan, lambda p: self.rel(p, scan.root))), data)
        lines = [_("Trovati {groups} gruppi di duplicati in {root} ({copies} copie, {size} recuperabili):",
                   groups=len(scan.duplicates), root=where, copies=scan.duplicate_file_count,
                   size=format_size(scan.wasted_bytes))]
        for i, g in enumerate(scan.duplicates[:10], 1):
            lines.append(f"\n[{i}] {g.keep.name} — {format_size(g.size_bytes)} × {len(g.files)} ({_(g.keep.category)})")
            lines.append(_("    ✅ tengo:  {path}", path=self.rel(g.keep.path, scan.root)))
            for f in g.extras[:5]:
                lines.append(_("    🚮 copia: {path}", path=self.rel(f.path, scan.root)) + _note(g, f))
            if len(g.extras) > 5:
                lines.append(_("    … e altre {n} copie", n=len(g.extras) - 5))
        if len(scan.duplicates) > 10:
            lines.append("\n" + _("… e altri {n} gruppi (usa 'esporta report' per l'elenco completo).",
                                  n=len(scan.duplicates) - 10))
        lines.append(ctx.skipped_note(scan).strip() or "")
        lines += _versions_lines(scan, lambda p: self.rel(p, scan.root))
        # le copie (non i file da tenere) diventano risultati: etichette, filtri e Finder valgono su di loro
        copies = [str(f.path) for g in scan.duplicates for f in g.extras]
        rs = results.ResultSet.from_paths(_("copie duplicate"), copies, ctx.intelligence.index, "duplicati", limit=None)
        ctx.last_results = rs
        data["results"] = rs.to_dict()
        lines.append("\n" + _("Come vuoi procedere? 'cancella i duplicati' (vanno nel Cestino), "
                               "'organizza i file' o 'esporta il report'. Le {n} copie sono anche nel box a destra: "
                               "puoi etichettarle, es. 'etichetta questi risultati come da-verificare'.",
                               n=len(copies)))
        return CommandResult("\n".join(line for line in lines if line is not None), data)
