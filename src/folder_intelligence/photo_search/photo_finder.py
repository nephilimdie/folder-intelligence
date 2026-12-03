"""Cerca per foto: dove sono la stessa foto, le sue copie e i suoi ritagli, e le foto con lo stesso contenuto.

1. firme visive di tutte le immagini indicizzate (calcolate una volta, poi dal repository cifrato);
2. confronto rapido con la foto di riferimento (intera e ritagli adattati alle proporzioni);
3. i casi incerti si ricaricano e si verificano con OpenCV ORB + RANSAC;
4. a parte, le foto simili per contenuto: vicine alla foto di riferimento nei vettori di significato.
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any, Callable

from .image_signature import ImageSignature
from .match_kind import MatchKind
from .match_policy import MatchPolicy
from .orb_matcher import OrbMatcher
from .photo_match import PhotoMatch
from .signature_comparer import SignatureComparer
from .signature_reader import SignatureReader
from .signature_repository import SignatureRepository

IMAGE_EXT = (".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".tif", ".tiff", ".gif", ".bmp")
SHORTLIST = 150           # candidati incerti ricaricati per ritagli e verifica geometrica
UNCERTAIN = 0.50          # punteggio rapido minimo per entrare nella lista
FRAGMENT_SIDE = 1600      # lato della foto intera quando si cerca un suo pezzo (verifica geometrica)
FRAGMENT_FLOOR = 0.30     # cercando un pezzo di foto il confronto rapido sull'intera immagine è basso
CONTENT_MIN = 0.62        # somiglianza di significato minima per "stesso contenuto"
EMPTY = ImageSignature(0, bytes(48 * 16), 0.0)   # segnaposto per immagini illeggibili (proporzioni 0)

Progress = Callable[[str, int, int], None]


class PhotoFinder:
    def __init__(self, index: Any) -> None:
        self.index = index
        self.reader = SignatureReader()
        self.comparer = SignatureComparer()
        self.repository = SignatureRepository(index)

    # ------------------------------------------------------------ candidati e firme
    def candidates(self, root: Path | None = None) -> list[Path]:
        scope, args = ("AND path LIKE ?", [f"{root}/%"]) if root else ("", [])
        marks = ",".join("?" * len(IMAGE_EXT))
        with self.index.conn() as c:
            rows = c.execute(f"SELECT path FROM docs WHERE ext IN ({marks}) {scope}", [*IMAGE_EXT, *args]).fetchall()
        return [Path(r["path"]) for r in rows]

    def signatures(self, paths: list[Path], progress: Progress | None = None,
                   cancel: threading.Event | None = None, limit: int | None = None) -> Any:
        """Firme aggiornate (quelle mancanti o di file cambiati si calcolano e si salvano).

        Con `limit` (lavoro in background) ne calcola al massimo tante e restituisce quante ne ha fatte."""
        known = self.repository.known()
        out: dict[str, Any] = {}
        todo = []
        for p in paths:
            try:
                st = p.stat()
            except OSError:
                continue
            if getattr(st, "st_flags", 0) & 0x40000000:
                continue   # solo su iCloud: leggerla la scaricherebbe
            k = known.get(str(p))
            if k and k[0] == st.st_size and abs(k[1] - st.st_mtime) < 1:
                if k[2].aspect > 0:   # 0: immagine illeggibile, già provata
                    out[str(p)] = k[2]
            else:
                todo.append((p, st))
        if limit is not None:
            computed = 0
            for p, st in todo[:limit]:
                if cancel is not None and cancel.is_set():
                    break
                if progress and computed % 10 == 0:   # quante ne mancano in tutto, non solo in questo blocco
                    progress("signatures", computed, len(todo))
                sig = self.reader.read(p)
                self.repository.save(p, st.st_size, st.st_mtime, sig or EMPTY)   # illeggibile: non riprovare
                computed += 1
            return computed
        for i, (p, st) in enumerate(todo):
            if cancel is not None and cancel.is_set():
                break
            if progress and i % 25 == 0:
                progress("signatures", i, len(todo))
            sig = self.reader.read(p)
            self.repository.save(p, st.st_size, st.st_mtime, sig or EMPTY)
            if sig is not None:
                out[str(p)] = sig
        return out

    # ------------------------------------------------------------ ricerca
    def find(self, reference: Path, root: Path | None = None, progress: Progress | None = None,
             cancel: threading.Event | None = None, fragment: bool = False) -> list[PhotoMatch]:
        """Copie, ritagli e foto con lo stesso soggetto. `fragment`: la foto cercata è un pezzo
        (ritagliato dall'app): più candidati e sempre la verifica geometrica, che lo ritrova dentro l'intera."""
        floor = FRAGMENT_FLOOR if fragment else UNCERTAIN
        ref_img = self.reader.load(reference)
        if ref_img is None:
            return []
        ref_sig = self.reader.signature(ref_img)
        sigs = self.signatures([p for p in self.candidates(root) if p != reference], progress, cancel)
        matches: dict[str, PhotoMatch] = {}
        uncertain = []
        crops: dict[float, list] = {}
        for path, sig in sigs.items():
            fast = self.comparer.pair(ref_sig, sig)
            bucket = round(sig.aspect, 2)   # ritagli della foto di riferimento, uno per proporzione
            if bucket not in crops:
                crops[bucket] = [self.reader.signature(c) for c in self.comparer.crops(ref_img, sig.aspect)]
            for crop_sig in crops[bucket]:
                c = self.comparer.pair(crop_sig, sig, partial=True)
                fast = c if c.fast_score > fast.fast_score else fast
            decided = MatchPolicy.decide(fast)
            if decided:
                matches[path] = PhotoMatch(path, decided[1], decided[0])
            elif fast.fast_score >= floor:
                uncertain.append((fast.fast_score, path, sig))
        orb = None
        uncertain.sort(key=lambda u: -u[0])
        for i, (_score, path, sig) in enumerate(uncertain[:SHORTLIST]):
            if cancel is not None and cancel.is_set():
                break
            if progress and i % 10 == 0:
                progress("verify", i, min(len(uncertain), SHORTLIST))
            img = self.reader.load(Path(path))
            if img is None:
                continue
            fast = self.comparer.best(ref_sig, sig, cand_img=img)
            if fragment:   # il pezzo cercato è piccolo dentro la foto intera: serve più dettaglio
                img = self.reader.load(Path(path), FRAGMENT_SIDE) if img is not None else img   # la foto cercata è un ritaglio di questa?
            decided = MatchPolicy.decide(fast)
            if decided is None and (fragment or MatchPolicy.should_try_orb(fast)):
                orb = orb or OrbMatcher(ref_img)
                decided = MatchPolicy.decide(fast, orb.match(img))
            if decided:
                matches[path] = PhotoMatch(path, decided[1], decided[0])
        order = {MatchKind.SAME: 0, MatchKind.CROP: 1, MatchKind.GEOMETRIC: 2}
        found = sorted(matches.values(), key=lambda m: (order[m.kind], -m.score))
        return found + self.same_content(reference, {m.path for m in found} | {str(reference)}, root)

    def same_content(self, reference: Path, exclude: set[str], root: Path | None = None,
                     limit: int = 30) -> list[PhotoMatch]:
        """Foto diverse con lo stesso contenuto: vicine alla foto cercata nei vettori di significato."""
        from ..index import unpack

        with self.index.conn() as c:
            row = c.execute("SELECT embedding FROM docs WHERE path=?", (str(reference),)).fetchone()
        if not row or not row["embedding"]:
            return []
        near = self.index.semantic(list(unpack(row["embedding"])), root, limit * 4, CONTENT_MIN)
        return [PhotoMatch(p, s, MatchKind.CONTENT) for p, s in near
                if p not in exclude and p.lower().endswith(IMAGE_EXT)][:limit]
