"""Cosine similarity scoring (manual implementation + vectorized batch verification)."""

from __future__ import annotations

import math
from typing import Sequence

import numpy as np


class CosineScorer:
    """Computes cosine similarity in memory and normalizes precision per Gate 1."""

    @staticmethod
    def cosine_manual(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
        """Pure-Python dot-product and norm calculation for 3-record paper trace proof."""
        if len(vec_a) != len(vec_b):
            raise ValueError(f"Vector dimension mismatch: {len(vec_a)} vs {len(vec_b)}")

        dot = 0.0
        norm_a_sq = 0.0
        norm_b_sq = 0.0
        for a, b in zip(vec_a, vec_b):
            fa = float(a)
            fb = float(b)
            dot += fa * fb
            norm_a_sq += fa * fa
            norm_b_sq += fb * fb

        if norm_a_sq <= 0.0 or norm_b_sq <= 0.0:
            return 0.0

        score = dot / (math.sqrt(norm_a_sq) * math.sqrt(norm_b_sq))
        return max(0.0, min(1.0, score))

    @staticmethod
    def cosine_batch(query_vec: np.ndarray, candidate_matrix: np.ndarray) -> np.ndarray:
        """Vectorized cosine similarity over an (N, D) candidate matrix."""
        if candidate_matrix.shape[0] == 0:
            return np.empty((0,), dtype=np.float32)

        q = np.asarray(query_vec, dtype=np.float32)
        q_norm = float(np.linalg.norm(q))
        if q_norm == 0.0:
            return np.zeros((candidate_matrix.shape[0],), dtype=np.float32)

        q_unit = q / q_norm
        cand_norms = np.linalg.norm(candidate_matrix, axis=1)
        safe_norms = np.where(cand_norms > 0.0, cand_norms, 1.0)
        dots = candidate_matrix @ q_unit
        sims = np.where(cand_norms > 0.0, dots / safe_norms, 0.0)
        return np.clip(sims, 0.0, 1.0)

    @staticmethod
    def round_for_tie(score: float) -> float:
        """Gate 1 definition: scores equal after rounding to 4 decimal places trigger tie-break."""
        return round(float(score), 4)

    @staticmethod
    def to_percentage(score: float) -> float:
        """Gate 1 definition: similarity percentage = round(score * 100, 1)."""
        return round(max(0.0, min(1.0, float(score))) * 100.0, 1)
