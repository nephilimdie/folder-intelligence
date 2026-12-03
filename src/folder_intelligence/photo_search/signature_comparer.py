"""Confronta due immagini: intere e, se le proporzioni differiscono, sui ritagli (sinistra/centro/destra
o alto/centro/basso) adattati alle proporzioni dell'altra: così si trova anche una foto ritagliata."""

from __future__ import annotations

import math

from .fast_comparison import FastComparison
from .image_signature import ImageSignature
from .signature_reader import SignatureReader

ASPECT_TOLERANCE = 0.08   # sotto questa differenza (log) le proporzioni sono "uguali": niente ritagli
MIN_CONTRAST = 18.0       # sotto: immagine quasi uniforme (foglio bianco), decide solo la verifica geometrica


class SignatureComparer:
    def __init__(self) -> None:
        self.reader = SignatureReader()

    @staticmethod
    def pair(a: ImageSignature, b: ImageSignature, partial: bool = False) -> FastComparison:
        hash_sim = 1 - bin(a.dhash ^ b.dhash).count("1") / 64
        color_sim = 1 - sum(abs(x - y) for x, y in zip(a.colors, b.colors)) / (len(a.colors) * 255)
        aspect_sim = math.exp(-2.2 * abs(math.log(max(a.aspect, 1e-6) / max(b.aspect, 1e-6))))
        fast = max(0.0, min(1.0, hash_sim * 0.52 + color_sim * 0.38 + aspect_sim * 0.10))
        informative = min(a.contrast, b.contrast) >= MIN_CONTRAST
        return FastComparison(hash_sim, color_sim, aspect_sim, fast, partial, informative)

    def best(self, ref: ImageSignature, cand: ImageSignature, ref_img=None, cand_img=None) -> FastComparison:
        """Il confronto migliore tra intero contro intero e i ritagli disponibili (immagini già caricate)."""
        best = self.pair(ref, cand)
        if ref_img is not None:      # il candidato è un ritaglio della foto di riferimento
            for crop in self.crops(ref_img, cand.aspect):
                c = self.pair(self.reader.signature(crop), cand, partial=True)
                best = c if c.fast_score > best.fast_score else best
        if cand_img is not None:     # la foto di riferimento è un ritaglio del candidato
            for crop in self.crops(cand_img, ref.aspect):
                c = self.pair(ref, self.reader.signature(crop), partial=True)
                best = c if c.fast_score > best.fast_score else best
        return best

    @staticmethod
    def crops(img, target_aspect: float) -> list:
        h, w = img.shape[:2]
        source = w / h if h else 1.0
        if target_aspect <= 0 or abs(math.log(source / target_aspect)) < ASPECT_TOLERANCE:
            return []
        if source > target_aspect:   # più larga: si taglia in orizzontale
            cw = max(1, round(h * target_aspect))
            return [img[:, x:x + cw] for x in (0, (w - cw) // 2, w - cw)]
        ch = max(1, round(w / target_aspect))
        return [img[y:y + ch, :] for y in (0, (h - ch) // 2, h - ch)]
