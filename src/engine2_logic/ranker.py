"""CandidateRanker — orchestrates semantic scoring, Top-K heap ranking, and baseline comparison."""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from src.engine2_logic.embedder import Embedder, deserialize_matrix
from src.engine2_logic.models import (
    BaselineLikeCandidate,
    RankedCandidate,
    ValidationError,
)
from src.engine2_logic.scorer import CosineScorer
from src.engine2_logic.topk_heap import HeapItem, TopKMinHeap


class CandidateRanker:
    """Coordinates Engine 1 candidate fetch + Engine 2 embedding, cosine scoring, and tie-breaking."""

    def __init__(self, db_manager: Any, embedder: Embedder) -> None:
        self.db = db_manager
        self.embedder = embedder
        self.scorer = CosineScorer()

    def search(
        self,
        query_text: Optional[str] = None,
        job_id: Optional[int] = None,
        min_gpa: float = 0.0,
        top_k: int = 10,
        randomize_db_order: bool = False,
        compare_like: bool = True,
        log_search: bool = True,
    ) -> Dict[str, Any]:
        """Execute semantic search and deterministic ranking in application memory."""
        if min_gpa is None:
            min_gpa = 0.0
        min_gpa = float(min_gpa)
        if not (0.0 <= min_gpa <= 10.0):
            raise ValidationError("min_gpa must be between 0.0 and 10.0.")
        top_k = int(top_k)
        if top_k <= 0 or top_k > 200:
            raise ValidationError("top_k must be between 1 and 200.")

        effective_query = (query_text or "").strip()
        selected_job = None

        t_start = time.perf_counter()
        if job_id is not None:
            selected_job = self.db.get_job(int(job_id))
            if not effective_query:
                effective_query = selected_job.to_embedding_text()
            else:
                effective_query = f"{selected_job.to_embedding_text()} {effective_query}"
        if not effective_query:
            raise ValidationError("Search query or valid job_id is required.")

        # 1. Embed query (or reuse stored job embedding when no custom text overrides it)
        t_embed0 = time.perf_counter()
        if selected_job is not None and not (query_text or "").strip() and selected_job.embedding:
            query_vec = self.embedder.decode_bytes(selected_job.embedding)
        else:
            query_vec = self.embedder.encode(effective_query)
        embed_ms = (time.perf_counter() - t_embed0) * 1000.0

        # 2. Fetch rows from Engine 1 (never ordered by relevance in SQL)
        t_fetch0 = time.perf_counter()
        rows = self.db.fetch_candidates(min_gpa=min_gpa if min_gpa > 0.0 else None, randomize_order=randomize_db_order)
        db_fetch_ms = (time.perf_counter() - t_fetch0) * 1000.0

        total_in_db = self.db.count_candidates()
        if total_in_db == 0:
            return self._empty_response(effective_query, min_gpa, top_k, "EMPTY_DATASET", "No candidate profiles in database yet.")
        if not rows:
            return self._empty_response(
                effective_query,
                min_gpa,
                top_k,
                "NO_MATCHES_AFTER_FILTER",
                f"No candidates met min_gpa >= {min_gpa:.1f}. Try lowering the GPA filter.",
            )

        # 3. Compute cosine similarity in memory
        t_score0 = time.perf_counter()
        dim = self.embedder.dim
        mat = deserialize_matrix((r["embedding"] for r in rows), dim=dim)
        sims = self.scorer.cosine_batch(query_vec, mat)
        scoring_ms = (time.perf_counter() - t_score0) * 1000.0

        # 4. Hand-built Top-K Min-Heap with deterministic 4-key tie-breaker
        t_rank0 = time.perf_counter()
        heap = TopKMinHeap(k=top_k)
        for pos, (row, raw_sim) in enumerate(zip(rows, sims), start=1):
            raw_f = float(raw_sim)
            item = HeapItem(
                candidate_id=int(row["candidate_id"]),
                name=str(row["name"]),
                branch=str(row["branch"]),
                skills=str(row["skills"]),
                summary=str(row["summary"]),
                gpa=float(row["gpa"]),
                graduation_year=int(row["graduation_year"]),
                raw_score=raw_f,
                score_4dp=self.scorer.round_for_tie(raw_f),
                similarity_pct=self.scorer.to_percentage(raw_f),
                db_row_position=pos,
            )
            heap.push(item)

        ordered_items = heap.pop_sorted()
        ranking_ms = (time.perf_counter() - t_rank0) * 1000.0

        # 5. Baseline SQL LIKE query for side-by-side FR-10 comparison
        like_rows = []
        like_ids = set()
        if compare_like:
            like_query = (query_text or "").strip() or (selected_job.required_skills if selected_job else effective_query)
            like_rows = self.db.search_sql_like(like_query, min_gpa=min_gpa if min_gpa > 0.0 else None, limit=top_k)
            like_ids = {int(r["candidate_id"]) for r in like_rows}

        query_concepts = set(self.embedder.explain_concepts(effective_query, top_n=4))
        email_by_id = {int(r["candidate_id"]): str(r.get("email") or "") for r in rows}
        ranked_results: List[Dict[str, Any]] = []
        for idx, item in enumerate(ordered_items, start=1):
            cand_concepts = self.embedder.explain_concepts(f"{item.skills} {item.summary}", top_n=3)
            shared = [c for c in cand_concepts if c in query_concepts] or cand_concepts[:2]
            rc = RankedCandidate(
                rank=idx,
                candidate_id=item.candidate_id,
                name=item.name,
                branch=item.branch,
                skills=item.skills,
                summary=item.summary,
                gpa=item.gpa,
                graduation_year=item.graduation_year,
                raw_score=round(item.raw_score, 6),
                score_4dp=item.score_4dp,
                similarity_pct=item.similarity_pct,
                matched_concepts=shared,
                db_row_position=item.db_row_position,
                found_by_like=item.candidate_id in like_ids,
                email=email_by_id.get(item.candidate_id, ""),
            )
            ranked_results.append(rc.__dict__)

        like_baseline: List[Dict[str, Any]] = []
        for idx, r in enumerate(like_rows, start=1):
            lc = BaselineLikeCandidate(
                rank=idx,
                candidate_id=int(r["candidate_id"]),
                name=str(r["name"]),
                branch=str(r["branch"]),
                skills=str(r["skills"]),
                gpa=float(r["gpa"]),
                graduation_year=int(r["graduation_year"]),
            )
            like_baseline.append(lc.__dict__)

        # Two-Order comparison: Semantic Rank vs. Raw DB Insertion Order of the top-K set
        db_insertion_order = sorted(
            [
                {
                    "candidate_id": r["candidate_id"],
                    "name": r["name"],
                    "gpa": r["gpa"],
                    "semantic_rank": r["rank"],
                    "similarity_pct": r["similarity_pct"],
                    "db_row_position": r["db_row_position"],
                }
                for r in ranked_results
            ],
            key=lambda x: x["db_row_position"],
        )

        total_ms = (time.perf_counter() - t_start) * 1000.0
        if log_search:
            self.db.record_search_log(
                query_text=effective_query,
                min_gpa=min_gpa,
                top_k=top_k,
                semantic_count=len(ranked_results),
                like_count=len(like_baseline),
                total_ms=round(total_ms, 3),
            )

        rescued_count = sum(1 for r in ranked_results if not r["found_by_like"])
        return {
            "query": effective_query,
            "job_id": job_id,
            "min_gpa": min_gpa,
            "top_k": top_k,
            "total_candidates_in_db": total_in_db,
            "qualified_count": len(rows),
            "capped_at_top_k": len(rows) > top_k,
            "empty_state": None,
            "message": None,
            "randomize_db_order": randomize_db_order,
            "results": ranked_results,
            "like_baseline": like_baseline,
            "db_insertion_order_comparison": db_insertion_order,
            "rescued_by_semantic": rescued_count,
            "timings_ms": {
                "embed": round(embed_ms, 3),
                "db_fetch": round(db_fetch_ms, 3),
                "scoring": round(scoring_ms, 3),
                "ranking": round(ranking_ms, 3),
                "total": round(total_ms, 3),
            },
        }

    @staticmethod
    def _empty_response(query: str, min_gpa: float, top_k: int, state: str, msg: str) -> Dict[str, Any]:
        return {
            "query": query,
            "job_id": None,
            "min_gpa": min_gpa,
            "top_k": top_k,
            "total_candidates_in_db": 0 if state == "EMPTY_DATASET" else None,
            "qualified_count": 0,
            "capped_at_top_k": False,
            "empty_state": state,
            "message": msg,
            "randomize_db_order": False,
            "results": [],
            "like_baseline": [],
            "db_insertion_order_comparison": [],
            "rescued_by_semantic": 0,
            "timings_ms": {"embed": 0.0, "db_fetch": 0.0, "scoring": 0.0, "ranking": 0.0, "total": 0.0},
        }
