"""Document intelligence: comprensione del contenuto di qualsiasi file + ricerca.

Pipeline per file:
  1. metadati (stat + Spotlight `mdls`: provenienza download, autore, pagine, GPS…)
  2. estrazione con il primo estrattore adatto (vedi cartella extractors/)
  3. comprensione AI (modello testuale): categoria, titolo, descrizione, tag, date, importi
  4. embedding (modello scelto nelle impostazioni, vedi vectors/) per la ricerca semantica
  5. salvataggio nell'indice (incrementale)

Ricerca ibrida (reciprocal rank fusion): FTS5 + semantica + Spotlight + nome file.
"""

from __future__ import annotations

import os
import re

import asyncio
import atexit
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from . import shell
from .ai import AIEngine
from .classifier import CATEGORIES, RuleClassifier
from .documents import DocumentFields, VisualReader
from .extractors import ExtractContext, Extraction, Extractor, load_extractors
from .engines.base import TEXT, VISION
from .i18n import N_, _, language_name
from .index import Index, query_terms
from .ocr import OcrEngineKind, build_ocr
from .threads import Cancelled, Timeout
from .documents.email_header import read_email
from .documents.enrichment_policy import EnrichmentPolicy
from .vectors import EmbeddingProfile, EmbeddingStore, embedding_text
from . import prompts

EXTRACT_TIMEOUT = 240  # secondi massimi per file (OCR + modello visivo inclusi)
MAX_FILE_BYTES = 2 * 1024 ** 3  # oltre: solo metadati
PHASE_BATCH = int(os.environ.get("FI_PHASE_BATCH", "16"))  # file per blocco (cambio modello)
VISUAL_EXT = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".tif", ".tiff", ".gif", ".bmp",
              ".pdf", ".mp4", ".mov", ".m4v", ".mkv", ".avi"}  # possono richiedere il modello visivo


# File che non sono documenti: dati interni di app, lock, frammenti con nomi-identificativo.
# Si contano nelle scansioni (spazio, duplicati) ma non si "leggono" né si riassumono.
NOT_CONTENT_EXT = {".abcdp", ".abcddb", ".abcdg", ".abcds", ".lockfile", ".lock", ".tmp", ".temp", ".part",
                   ".crdownload", ".download", ".partial", ".swp", ".db-wal", ".db-shm", ".sqlite-wal",
                   ".sqlite-shm", ".plist", ".icloud", ".localized", ".ds_store", ".ini", ".log", ".cache",
                   ".map", ".pyc", ".o", ".class", ".dylib", ".so", ".dll"}
_ID_NAME = re.compile(r"^[0-9a-f]{8}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{12}$|^[0-9a-f]{16,}$", re.I)


def is_content(path: Path) -> bool:
    """True se vale la pena leggerlo e capirlo (documenti, immagini, media, archivi, testo)."""
    ext = path.suffix.lower()
    if ext in NOT_CONTENT_EXT:
        return False
    if not ext and _ID_NAME.match(path.name):
        return False  # es. "4A1865C8-3F9E-…": frammenti interni di app
    return True


def required_terms(n: int) -> int:
    """Quante parole della ricerca devono comparire nel testo: 1 su 1, 2 su 2-3, metà oltre."""
    return 1 if n <= 1 else 2 if n <= 3 else (n + 1) // 2

def expand_system() -> str:
    from .i18n import LANGUAGE_NAMES

    return prompts.instruction("search.expand", languages=", ".join(LANGUAGE_NAMES.values()))


def summary_system() -> str:
    """Istruzioni per capire un file; titolo, descrizione e tag in inglese (la lingua dell'indice)."""
    return prompts.instruction("summary.system", categories=", ".join(CATEGORIES), language=prompts.INDEX_LANGUAGE,
                               fields=DocumentFields.schema_hint())


@dataclass
class AnalyzeStats:
    analyzed: int = 0
    skipped_fresh: int = 0
    skipped_cloud: int = 0
    skipped_noncontent: int = 0
    errors: list[str] = field(default_factory=list)
    engines: dict[str, int] = field(default_factory=dict)
    seconds: float = 0.0


@dataclass
class Hit:
    path: str
    score: float
    doc: dict[str, Any] | None
    snippet: str = ""
    sources: list[str] = field(default_factory=list)


class DocumentIntelligence:
    def __init__(self, ai: AIEngine | None = None, index: Index | None = None, use_vision: bool = True,
                 extractors: list[Extractor] | None = None) -> None:
        self.ai = ai
        self.index = index or Index()
        self.use_vision = use_vision
        self.extractors = extractors if extractors is not None else load_extractors()
        self.rules = RuleClassifier()
        self._tmp = Path(tempfile.mkdtemp(prefix="folder-intelligence-"))  # permessi 0700
        _TEMP_DIRS.append(self._tmp)
        self._expansions: dict[str, list[str]] = {}
        # modello per i riassunti dell'indicizzazione (FI_INDEX_MODEL; "" = quello principale)
        from . import settings

        # lettura: catena OCR e modelli scelti nelle impostazioni (il banco di prova li cambia)
        self.configure_reading(build_ocr(OcrEngineKind.parse(settings.ocr_engine()), ai, settings.ocr_model()),
                               settings.document_model(), settings.index_model())
        # vettori: soglie del modello in uso; se il modello è cambiato i vecchi vettori si ricalcolano
        embed_model = getattr(ai, "embed_model", "") if ai else ""
        self.embedding = EmbeddingProfile.for_model(embed_model)
        if embed_model:
            EmbeddingStore(self.index).use_model(embed_model)
        # persone e animali nelle foto (volti solo se attivato nelle impostazioni)
        from .people import PeopleService

        self.people = PeopleService(self.index)
        from .audio import build_transcriber

        self.transcriber = build_transcriber()   # Whisper locale per il parlato (None se spento o assente)
        self._audio_requeued = False

    def configure_reading(self, ocr, document_model: str, summary_model: str | None) -> None:
        """Motore OCR, modello per i documenti fotografati e modello per i riassunti."""
        self.ocr = ocr
        self.document_model = document_model
        self.index_model: str | None = summary_model or None
        from . import settings

        self.describe_photos = settings.load().describe_photos
        self.audio_max_seconds = settings.load().audio_max_minutes * 60.0

    # --------------------------------------------------------------- estrazione
    async def extract(self, path: Path, vision: bool | None = None) -> Extraction:
        use_vision = self.use_vision if vision is None else (vision and self.use_vision)
        visual = VisualReader(self.ocr, self.ai, self.document_model, use_vision, self.describe_photos)
        ctx = ExtractContext(ai=self.ai, use_vision=use_vision, tmpdir=self._tmp, visual=visual,
                             deep=vision is not False, photos=self.people.analyzer,
                             transcriber=self.transcriber if vision is not False else None,
                             audio_max_seconds=self.audio_max_seconds)
        last_error = ""
        for ex in self.extractors:
            if not ex.supports(path) or not await ex.available(ctx):
                continue
            try:
                res = await asyncio.wait_for(ex.extract(path, ctx), EXTRACT_TIMEOUT)
            except (asyncio.TimeoutError, Timeout):
                last_error = f"{ex.name}: timeout"
                continue
            except Exception as e:  # noqa: BLE001 - si prova il prossimo estrattore
                last_error = f"{ex.name}: {e}"
                continue
            if res is not None and not res.empty and ex.name != "generic":
                return res
            if res is not None and ex.name == "generic":
                return res
        return Extraction(metadata={"error": last_error} if last_error else {}, engine="none")

    async def understand(self, path: Path, ex: Extraction, meta: dict[str, Any]) -> dict[str, Any]:
        """Usa il modello testuale per categoria/descrizione/tag; senza AI usa regole e testo."""
        rule = self.rules.classify(path)
        fallback_desc = (ex.description or ex.text.strip().split("\n")[0])[:240]
        base = {"category": rule["category"], "title": path.stem, "description": fallback_desc,
                "tags": [], "date": None, "amount": None, "source": "rules"}
        if not (self.ai and await self.ai.is_available()) or (not ex.text.strip() and not ex.description):
            return base
        if ex.photo is not None and not ex.description and len(ex.text.strip()) < 80:
            return base  # foto con poche scritte: titolo e tag vengono da scena, persone e volti
        useful_meta = {k: v for k, v in meta.items() if k in (
            "Kind", "WhereFroms", "ContentCreationDate", "Authors", "Title", "NumberOfPages",
            "DurationSeconds", "AcquisitionModel", "Latitude", "Longitude")}
        prompt = (f"File name: {path.name}\nType: {meta.get('Kind', path.suffix)}\n"
                  f"Metadata: {useful_meta}\n\n"
                  + (f"Visual description:\n{ex.description[:1200]}\n\n" if ex.description else "")
                  + (f"Extracted text:\n{ex.text[:2500]}" if ex.text.strip() else ""))
        data = None
        if self.index_model and self.index_model != getattr(self.ai, "model", None):
            try:  # modello più leggero per indicizzare (il 14b resta per chat e domande)
                data = await self.ai.generate_json(prompt, system=summary_system(), model=self.index_model)
            except Exception:
                self.index_model = None  # non disponibile: si usa il modello principale
        if data is None:
            try:
                data = await self.ai.generate_json(prompt, system=summary_system())
            except Exception:
                return base
        cat = str(data.get("category", "")).lower()
        tags = data.get("tags") if isinstance(data.get("tags"), list) else []
        return {
            "category": cat if cat in CATEGORIES else rule["category"],
            "title": str(data.get("title") or path.stem)[:150],
            "description": str(data.get("description") or fallback_desc)[:600],
            "tags": [str(t).lower()[:40] for t in tags][:12],
            "date": data.get("date") if data.get("date") not in ("null", "") else None,
            "amount": data.get("amount") if data.get("amount") not in ("null", "") else None,
            "doc_type": str(data.get("doc_type") or "").lower()[:40] or None,
            "fields": DocumentFields.from_dict(data.get("fields")),
            "source": "ai",
        }

    async def analyze(self, path: Path, force: bool = False, deep: bool = True) -> dict[str, Any]:
        """Analizza un file (o restituisce l'analisi in indice se il file non è cambiato).

        `deep=False` è il passo veloce: testo, OCR ed embedding, niente modello visivo né riassunto
        dell'AI (il file è subito cercabile; la comprensione arriva dopo con `enrich`)."""
        st = path.stat()
        if not force and self.index.fresh(path, st.st_size, st.st_mtime):
            return self.index.get(path)  # type: ignore[return-value]
        deep = deep and EnrichmentPolicy.needs_ai(path)   # dati, codice, email: basta il passo veloce
        return await self._finish(await self._read(path, vision=deep), understand=deep)

    async def _read(self, path: Path, vision: bool = True) -> tuple[Path, os.stat_result, dict[str, Any], Extraction]:
        """Fase 1: metadati ed estrazione (OCR, modello visivo per immagini/scansioni/video)."""
        st = path.stat()
        if st.st_flags & 0x40000000 if hasattr(st, "st_flags") else False:
            raise CloudOnly(path)
        spotlight = asyncio.ensure_future(shell.mdls(path))   # metadati in parallelo alla lettura
        try:
            ex = Extraction(engine="metadata-only") if st.st_size > MAX_FILE_BYTES else await self.extract(path, vision)
        finally:
            meta = await spotlight
        meta.update(ex.metadata)
        return path, st, meta, ex

    async def _finish(self, read: tuple[Path, os.stat_result, dict[str, Any], Extraction],
                      understand: bool = True) -> dict[str, Any]:
        """Fase 2: comprensione con il modello di testo, embedding, salvataggio nell'indice."""
        path, st, meta, ex = read
        info = await self.understand(path, ex, meta) if understand else self._quick_info(path, ex)
        meta.update({k: info[k] for k in ("date", "amount", "doc_type") if info.get(k)})
        # campi del documento: quelli letti dall'immagine, completati da quelli del riassunto
        fields = DocumentFields.from_dict(meta.get("fields")).merged_with(info.get("fields") or DocumentFields())
        if not fields.empty:
            meta["fields"] = fields.to_dict()
            info["tags"] = list(dict.fromkeys([*info["tags"], *fields.search_terms()]))[:14]
        # da completare con la comprensione dell'AI? (solo se c'è qualcosa da capire)
        meta["enriched"] = bool(understand) or not EnrichmentPolicy.needs_ai(path) \
            or not (ex.text.strip() or path.suffix.lower() in VISUAL_EXT)

        doc = {
            "path": str(path), "name": path.name, "ext": path.suffix.lower(), "size": st.st_size,
            "mtime": st.st_mtime, "kind": meta.get("Kind", ""), "category": info["category"],
            "title": info["title"], "description": info["description"], "tags": info["tags"],
            "text": (ex.text + ("\n\n" + ex.description if ex.description else ""))[:20_000],
            "metadata": meta, "engine": ex.engine + ("+ai" if info["source"] == "ai" else ""),
            "analyzed_at": None, "error": meta.get("error"),
        }
        embedding = None
        if self.ai and await self.ai.can_embed():
            try:
                vecs = await self.ai.embed([embedding_text(doc)])
                embedding = vecs[0] if vecs else None
            except Exception:
                embedding = None
        self.index.upsert(doc, embedding)
        if ex.photo is not None:  # scena, persone e volti della foto (repository cifrato nell'indice)
            self.people.repository.save_photo(str(path), ex.photo.facts, ex.photo.faces, ex.photo.faces_checked)
        return self.index.get(path)  # type: ignore[return-value]

    def _quick_info(self, path: Path, ex: Extraction) -> dict[str, Any]:
        """Passo veloce: categoria dalle regole, titolo dal nome, prima riga del testo, date trovate."""
        from .dates import query_dates

        rule = self.rules.classify(path)
        mail = read_email(path)
        if mail:   # email: oggetto, mittente e data dall'intestazione (niente AI)
            return {"category": rule["category"], "title": mail["subject"] or path.stem,
                    "description": " — ".join(x for x in (mail["sender"], mail["first_line"]) if x)[:240],
                    "tags": ["email"], "date": mail["date"], "amount": None, "source": "fast"}
        first = next((ln.strip() for ln in ex.text.splitlines() if len(ln.strip()) > 3), "")
        specs = query_dates(path.stem + " " + ex.text[:1500])
        day = next((s.start.isoformat() for s in specs if s.kind == "day"), None)
        return {"category": rule["category"], "title": path.stem, "description": (ex.description or first)[:240],
                "tags": [], "date": day, "amount": None, "source": "fast"}

    def pending_enrichment(self, root: Path | None = None, limit: int | None = None) -> list[Path]:
        """File indicizzati col passo veloce che aspettano la comprensione dell'AI (i più recenti prima)."""
        if self.transcriber is not None and not self._audio_requeued:
            from .audio import AudioQueue

            AudioQueue.requeue(self.index)   # audio e video indicizzati prima: il loro parlato diventa cercabile
            self._audio_requeued = True
        return [Path(p) for p in self.index.needs_enrichment(root, limit)]

    async def enrich(self, root: Path | None = None, limit: int | None = None,
                     progress: Callable[..., None] | None = None, cancel: threading.Event | None = None,
                     concurrency: int = 2) -> "AnalyzeStats":
        """Seconda fase: riassunto dell'AI e lettura visiva per i file già cercabili."""
        paths = [p for p in self.pending_enrichment(root, limit) if p.exists()]
        return await self.analyze_many(paths, force=True, progress=progress, cancel=cancel,
                                       concurrency=concurrency, deep=True, phase="enrich")

    async def _analyze_in_phases(self, todo: list[Path], stats: "AnalyzeStats",
                                 progress: Callable[..., None] | None, cancel: threading.Event | None,
                                 concurrency: int) -> None:
        sem = asyncio.Semaphore(concurrency)
        done = 0

        def stop() -> bool:
            return cancel is not None and cancel.is_set()

        async def guarded(fn, p, *args):
            async with sem:
                if stop():
                    return None
                try:
                    return await fn(*args)
                except Exception as e:  # noqa: BLE001
                    stats.errors.append(f"{p.name}: {e}")
                    return None

        for i in range(0, len(todo), PHASE_BATCH):
            if stop():
                return
            batch = todo[i:i + PHASE_BATCH]
            visual = [p for p in batch if p.suffix.lower() in VISUAL_EXT]
            if visual:
                await self.ai.release(TEXT)          # 1) spazio al modello visivo
            if progress:
                progress("analyze", done, len(todo), _("intelligence.reading_files", n=len(batch)))
            reads = await asyncio.gather(*(guarded(self._read, p, p, EnrichmentPolicy.needs_ai(p)) for p in batch))
            if visual:
                await self.ai.release(VISION)        # 2) spazio al modello di testo
            for p, r in zip(batch, reads):
                if r is None or stop():
                    continue
                if progress:
                    progress("analyze", done, len(todo), p.name)
                doc = await guarded(self._finish, p, r, EnrichmentPolicy.needs_ai(p))
                if doc is not None:
                    stats.analyzed += 1
                    eng = doc.get("engine", "?")
                    stats.engines[eng] = stats.engines.get(eng, 0) + 1
                done += 1
                if progress:
                    progress("analyze", done, len(todo), p.name)

    async def analyze_many(
        self, paths: list[Path], limit: int | None = None, force: bool = False,
        progress: Callable[..., None] | None = None, cancel: threading.Event | None = None,
        concurrency: int = 2, deep: bool = True, phase: str = "analyze",
    ) -> AnalyzeStats:
        from .watching.moved_files import MovedFiles

        stats = AnalyzeStats()
        start = time.monotonic()
        moved = MovedFiles(self.index)
        todo: list[Path] = []
        if not deep:
            concurrency = max(concurrency, 4)  # niente AI generativa: si può parallelizzare di più
        for p in paths:
            try:
                st = p.lstat()
            except OSError:
                continue
            if not is_content(p):
                stats.skipped_noncontent += 1
            elif getattr(st, "st_flags", 0) & 0x40000000:
                stats.skipped_cloud += 1
            elif not force and (self.index.fresh(p, st.st_size, st.st_mtime) or moved.adopt(p, st)):
                stats.skipped_fresh += 1   # già analizzato (anche se spostato o rinominato)
            else:
                todo.append(p)
        if limit is not None:
            todo = todo[:limit]

        sem = asyncio.Semaphore(concurrency)
        done = 0
        if progress:
            progress(phase, 0, len(todo))

        # Poca memoria e motori diversi per testo e immagini (es. llama.cpp + Ollama): si lavora a
        # blocchi, prima tutte le letture visive del blocco (modello di testo scaricato), poi tutta
        # la comprensione (modello visivo scaricato): mai i due modelli grandi insieme in memoria.
        swap = getattr(self.ai, "swap_text_and_vision", None)
        if deep and self.ai and self.use_vision and todo and callable(swap) and swap() \
                and await self.ai.can_see():
            await self._analyze_in_phases(todo, stats, progress, cancel, concurrency)
            self.index.flush(force=True)
            if cancel is not None and cancel.is_set():
                raise Cancelled()
            stats.seconds = time.monotonic() - start
            return stats

        async def one(p: Path) -> None:
            nonlocal done
            if cancel is not None and cancel.is_set():
                return
            async with sem:
                if cancel is not None and cancel.is_set():
                    return
                if progress:
                    progress(phase, done, len(todo), p.name)  # file in lavorazione
                try:
                    doc = await self.analyze(p, force=True, deep=deep)
                    stats.analyzed += 1
                    eng = (doc or {}).get("engine", "?")
                    stats.engines[eng] = stats.engines.get(eng, 0) + 1
                except Exception as e:  # noqa: BLE001
                    stats.errors.append(f"{p.name}: {e}")
            done += 1
            if progress:
                progress(phase, done, len(todo), p.name)

        await asyncio.gather(*(one(p) for p in todo))
        self.index.flush(force=True)
        if cancel is not None and cancel.is_set():
            raise Cancelled()
        stats.seconds = time.monotonic() - start
        return stats

    # ------------------------------------------------------------------ ricerca
    async def search(self, query: str, root: Path | None = None, limit: int = 20,
                     names: list[Path] | None = None, precise: bool = True) -> list[Hit]:
        """Ricerca ibrida con reciprocal rank fusion.

        `precise` (comando "cerca"): il testo deve contenere quasi tutte le parole cercate e il
        significato deve superare una soglia alta; se niente è davvero pertinente → nessun
        risultato. Le domande ("chiedi") usano precise=False: più fonti, le filtra il modello."""
        K = 60
        scores: dict[str, float] = {}
        snippets: dict[str, str] = {}
        sources: dict[str, list[str]] = {}

        def add(ranked: list[str], label: str, weight: float = 1.0) -> None:
            for rank, p in enumerate(ranked):
                scores[p] = scores.get(p, 0) + weight / (K + rank + 1)
                sources.setdefault(p, []).append(label)

        # date citate ("31/03/2024", "marzo 2024"): contano come filtro, non come parole qualsiasi
        from .dates import query_dates, strip_dates

        date_specs = query_dates(query)
        text_query = strip_dates(query, date_specs) if date_specs else query
        dated: set[str] = set()
        for spec in date_specs:
            dated.update(self.index.dated(spec, root))
        if date_specs:
            add(sorted(dated), N_("common.date"), 1.6)

        need = required_terms(len(query_terms(text_query))) if precise else 1
        fts = self.index.fts(text_query, root, 50, min_match=need) if query_terms(text_query) else []
        add([p for p, _s, _n in fts], N_("intelligence.text"), 1.0)
        # solo titoli e nomi dei file: "Curriculum Vitae" non deve perdersi tra le email che citano
        # cento volte la parola (nel testo pesano di più e la ricerca qui sopra ne tiene solo 50)
        named = self.index.fts(text_query, root, 200, min_match=need, titles_only=True) \
            if query_terms(text_query) else []
        add([p for p, _s, _n in named], N_("intelligence.name"), 1.0)
        for p, _score, snip in fts:
            snippets.setdefault(p, snip)

        if self.ai and await self.ai.can_embed() and self.index.stats(root)["with_embedding"]:
            try:
                expanded = await self.expand_query(query)
                if expanded:   # equivalenti in altre lingue: trovano anche titoli e riassunti in inglese
                    extra = self.index.fts(" ".join(expanded), root, 50, min_match=2)
                    add([p for p, _s, _n in extra], N_("intelligence.text"), 0.6)
                    for p, _score, snip in extra:
                        snippets.setdefault(p, snip)
                texts = [self.embedding.query(query)] + (
                    [self.embedding.query(query + ". " + ", ".join(expanded))] if expanded else [])
                vecs = await self.ai.embed(texts)
                # per ogni documento il punteggio migliore tra richiesta originale ed espansa:
                # i sinonimi aiutano ("macchina" → auto) ma a volte diluiscono ("mediazione")
                best: dict[str, float] = {}
                for vec in vecs:
                    for p, sc in self.index.semantic(vec, root, 50, min_score=0.0):
                        best[p] = max(best.get(p, 0.0), sc)
                sem = sorted(best.items(), key=lambda kv: -kv[1])
                if sem:
                    # soglia assoluta + relativa al migliore: evita risultati "vagamente simili"
                    floor = self.embedding.min_score if precise else self.embedding.loose_min
                    cut = max(floor, sem[0][1] - self.embedding.margin)
                    add([p for p, sc in sem if sc >= cut], N_("intelligence.meaning"), 1.2)
            except Exception:
                pass

        spot_query = " ".join(query_terms(text_query)) if precise else query
        # senza cartella: Spotlight in tutta la home, ma non nei dati interni delle app (~/Library, nascosti)
        spot = await shell.mdfind(spot_query, root or Path.home(), 80) if spot_query else []
        private = (str(Path.home() / "Library") + "/", "/.")
        add([str(p) for p in spot if p.is_file() and (root or not any(x in str(p) for x in private))],
            N_("intelligence.spotlight"), 0.8)

        if names:
            terms = query_terms(text_query)
            if terms:
                import unicodedata

                def norm(s: str) -> str:
                    s = unicodedata.normalize("NFKD", s.lower())
                    return "".join(c for c in s if not unicodedata.combining(c))

                matched = [str(p) for p in names if all(t in norm(p.name) for t in terms)]
                add(matched[:50], N_("common.name"), 1.1)

        if date_specs and dated and precise:
            # è stata chiesta una data precisa e qualcosa corrisponde: solo quei documenti…
            scores = {p: sc for p, sc in scores.items() if p in dated}
            # …e, se alcuni corrispondono anche alle parole cercate, solo quelli
            both = {p for p in scores if len(set(sources.get(p, []))) > 1}
            if both and query_terms(text_query):
                scores = {p: sc for p, sc in scores.items() if p in both}
        ranked = sorted(scores.items(), key=lambda kv: -kv[1])[:limit]
        return [Hit(p, s, self.index.get(p), snippets.get(p, ""), sources.get(p, [])) for p, s in ranked]

    async def expand_query(self, query: str) -> list[str]:
        """Sinonimi e termini collegati generati dall'AI (cache in memoria)."""
        key = query.strip().lower()
        if key in self._expansions:
            return self._expansions[key]
        words: list[str] = []
        if self.ai and await self.ai.is_available():
            try:
                data = await self.ai.generate_json(query, system=expand_system())
                kw = data.get("keywords")
                words = _keywords(kw)[:10]
            except Exception:
                words = []
        self._expansions[key] = words
        return words

    async def ask(self, question: str, root: Path | None = None, names: list[Path] | None = None,
                  paths: list[str] | None = None) -> tuple[str, list[Hit]]:
        """Risponde a una domanda usando i documenti più pertinenti (RAG locale).
        Con `paths` la risposta si basa solo su quei file (es. "? " dal riquadro Risultati)."""
        if paths:
            hits = [Hit(p, 1.0, d) for p in paths if (d := self.index.get(p))]
        else:
            hits = [h for h in await self.search(question, root, 8, names, precise=False) if h.doc]
        if not hits:
            return "", []
        if not (self.ai and await self.ai.is_available()):
            return "", hits
        context = []
        for i, h in enumerate(hits[:6], 1):
            d = h.doc or {}
            context.append(f"[{i}] {d.get('name')} — {d.get('description', '')}\n"
                           f"Metadata: {({k: v for k, v in (d.get('metadata') or {}).items() if k in ('date', 'amount', 'WhereFroms', 'ContentCreationDate')})}\n"
                           f"Content: {(d.get('text') or '')[:1200]}")
        messages = [
            {"role": "system", "content": prompts.instruction("ask.system", language=language_name())},
            {"role": "user", "content": "Documents:\n\n" + "\n\n".join(context) + f"\n\nQuestion: {question}"},
        ]
        try:
            answer = await self.ai.chat(messages)
        except Exception:
            answer = ""
        return answer, hits[:6]


def _keywords(raw: Any) -> list[str]:
    """Le parole proposte dal modello: alcuni rispondono con stringhe, altri con coppie
    {"term": …, "equivalent": …}; prendiamo le parole, mai la struttura."""
    words: list[str] = []
    for item in raw if isinstance(raw, list) else []:
        values = item.values() if isinstance(item, dict) else [item]
        for value in values:
            text = str(value).strip()
            if text and text.lower() not in (w.lower() for w in words):
                words.append(text)
    return words


_TEMP_DIRS: list[Path] = []


def cleanup_temp() -> None:
    """Rimuove le cartelle temporanee (immagini convertite, pagine renderizzate)."""
    import shutil

    for d in _TEMP_DIRS:
        shutil.rmtree(d, ignore_errors=True)
    _TEMP_DIRS.clear()


atexit.register(cleanup_temp)


class CloudOnly(Exception):
    def __init__(self, path: Path) -> None:
        super().__init__(_("intelligence.icloud_only_download_analyze", name=path.name))
