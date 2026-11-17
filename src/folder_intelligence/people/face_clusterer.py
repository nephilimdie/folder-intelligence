"""Raggruppa i volti nuovi: stesso gruppo se l'impronta è abbastanza simile al gruppo (centroide).

Soglie: SFace considera "stessa persona" una somiglianza coseno ≥ 0.363 (valore ufficiale OpenCV);
per gli animali (impronta generica di Apple) la soglia è più alta e il risultato è sperimentale.
"""

from __future__ import annotations

from .face_repository import FaceRepository
from .subject_kind import SubjectKind

THRESHOLDS = {(SubjectKind.PERSON,): 0.363, (SubjectKind.CAT, SubjectKind.DOG): 0.80}


class FaceClusterer:
    def __init__(self, repository: FaceRepository) -> None:
        self.repository = repository

    def run(self) -> int:
        """Assegna un gruppo ai volti che non ce l'hanno. Restituisce quanti ne ha assegnati."""
        import numpy as np

        assigned = 0
        for kinds, threshold in THRESHOLDS.items():
            rows = self.repository.vectors(kinds)
            if not rows:
                continue
            sums: dict[int, np.ndarray] = {}
            for _id, vec, group in rows:
                if group is not None:
                    sums[group] = sums.get(group, 0) + np.asarray(vec)
            next_id = self.repository.next_group_id()
            changes: dict[int, int] = {}
            for face_id, vec, group in rows:
                if group is not None:
                    continue
                v = np.asarray(vec)
                best, best_sim = None, threshold
                for g, total in sums.items():
                    sim = float(total @ v) / (float(np.linalg.norm(total)) or 1.0)
                    if sim >= best_sim:
                        best, best_sim = g, sim
                if best is None:
                    best, next_id = next_id, next_id + 1
                    sums[best] = v.copy()
                else:
                    sums[best] = sums[best] + v
                changes[face_id] = best
            if changes:
                self.repository.set_clusters(changes)
                assigned += len(changes)
        return assigned
