"""Hand-built size-K Min-Heap and deterministic 4-key tie-break comparator (Engine 2)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

from src.engine2_logic.models import ValidationError


@dataclass(frozen=True)
class HeapItem:
    """Candidate scoring record evaluated inside TopKMinHeap."""

    candidate_id: int
    name: str
    branch: str
    skills: str
    summary: str
    gpa: float
    graduation_year: int
    raw_score: float
    score_4dp: float
    similarity_pct: float
    db_row_position: int


def rank_priority_key(item: HeapItem) -> Tuple[float, float, int, int]:
    """Deterministic ordering key (smaller tuple = BETTER rank):
    1. Higher score_4dp (negated)
    2. Higher GPA (negated)
    3. Earlier graduation_year (ascending: 2025 before 2026)
    4. Lower candidate_id (ascending)
    """
    return (-item.score_4dp, -float(item.gpa), int(item.graduation_year), int(item.candidate_id))


def is_better(a: HeapItem, b: HeapItem) -> bool:
    """Return True iff candidate `a` outranks candidate `b` under deterministic tie-break."""
    return rank_priority_key(a) < rank_priority_key(b)


class TopKMinHeap:
    """Hand-built binary min-heap retaining the Top-K highest-ranked candidates in O(N log K).

    Root (index 0) always stores the WORST candidate currently inside the top-K set so
    incoming candidates can be admitted in O(log K) without sorting all N records.
    Built manually without Python's `heapq` or SQL `ORDER BY`.
    """

    def __init__(self, k: int) -> None:
        if k <= 0:
            raise ValidationError("top_k must be at least 1.")
        self.k = int(k)
        self._heap: List[HeapItem] = []

    def __len__(self) -> int:
        return len(self._heap)

    def push(self, item: HeapItem) -> None:
        """Insert candidate if heap has < K items or if it beats the current worst top-K item."""
        if len(self._heap) < self.k:
            self._heap.append(item)
            self._sift_up(len(self._heap) - 1)
        elif is_better(item, self._heap[0]):
            self._heap[0] = item
            self._sift_down(0)

    def pop_sorted(self) -> List[HeapItem]:
        """Extract all retained items in strict best-to-worst deterministic rank order."""
        worst_to_best: List[HeapItem] = []
        while self._heap:
            worst_to_best.append(self._pop_worst())
        worst_to_best.reverse()
        return worst_to_best

    def _pop_worst(self) -> HeapItem:
        top = self._heap[0]
        last = self._heap.pop()
        if self._heap:
            self._heap[0] = last
            self._sift_down(0)
        return top

    def _sift_up(self, idx: int) -> None:
        while idx > 0:
            parent = (idx - 1) // 2
            # Min-heap over "worstness": child belongs above parent if parent is BETTER than child
            if is_better(self._heap[parent], self._heap[idx]):
                self._heap[parent], self._heap[idx] = self._heap[idx], self._heap[parent]
                idx = parent
            else:
                break

    def _sift_down(self, idx: int) -> None:
        n = len(self._heap)
        while True:
            left = 2 * idx + 1
            right = 2 * idx + 2
            worst = idx

            if left < n and is_better(self._heap[worst], self._heap[left]):
                worst = left
            if right < n and is_better(self._heap[worst], self._heap[right]):
                worst = right

            if worst != idx:
                self._heap[idx], self._heap[worst] = self._heap[worst], self._heap[idx]
                idx = worst
            else:
                break
