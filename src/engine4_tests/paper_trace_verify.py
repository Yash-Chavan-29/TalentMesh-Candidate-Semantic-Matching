"""3-Record Paper Trace Verification (Gate 3 A1): hand-computed cosine & tie-break vs live Engine 2."""

from __future__ import annotations

import tempfile
from pathlib import Path

from src.engine1_db.db_manager import DatabaseManager
from src.engine2_logic.embedder import Embedder
from src.engine2_logic.models import Candidate
from src.engine2_logic.ranker import CandidateRanker
from src.engine2_logic.scorer import CosineScorer


def run_paper_trace() -> bool:
    embedder = Embedder()
    scorer = CosineScorer()

    with tempfile.TemporaryDirectory() as tmpdir:
        db = DatabaseManager(Path(tmpdir) / "paper_trace.db")
        records = [
            Candidate(
                candidate_id=101,
                name="Trace-Alpha",
                branch="BCA",
                skills="Node.js, Express, REST API",
                summary="Built server-side JS endpoints.",
                gpa=8.4,
                graduation_year=2025,
                embedding=embedder.encode_to_bytes("Skills: Node.js, Express, REST API. Summary: Built server-side JS endpoints."),
                embedding_dim=embedder.dim,
            ),
            Candidate(
                candidate_id=102,
                name="Trace-Beta",
                branch="B.Tech CSE",
                skills="Node.js, Express, REST API",
                summary="Built server-side JS endpoints.",
                gpa=9.1,
                graduation_year=2026,
                embedding=embedder.encode_to_bytes("Skills: Node.js, Express, REST API. Summary: Built server-side JS endpoints."),
                embedding_dim=embedder.dim,
            ),
            Candidate(
                candidate_id=103,
                name="Trace-Gamma",
                branch="B.Tech IT",
                skills="Figma, UI/UX, Wireframing",
                summary="Designed mobile prototypes.",
                gpa=9.6,
                graduation_year=2025,
                embedding=embedder.encode_to_bytes("Skills: Figma, UI/UX, Wireframing. Summary: Designed mobile prototypes."),
                embedding_dim=embedder.dim,
            ),
        ]
        for rec in records:
            db.create_candidate(rec)

        query = "Backend JavaScript"
        q_vec = embedder.encode(query)

        manual_scores = {}
        for rec in records:
            c_vec = embedder.decode_bytes(rec.embedding)
            manual_sim = scorer.cosine_manual(q_vec.tolist(), c_vec.tolist())
            manual_scores[rec.candidate_id] = (scorer.round_for_tie(manual_sim), scorer.to_percentage(manual_sim))

        ranker = CandidateRanker(db, embedder)
        res = ranker.search(query_text=query, top_k=3, log_search=False)
        live_ids = [r["candidate_id"] for r in res["results"]]

        # Expected: 102 (equal top score, higher GPA 9.1 > 8.4), then 101, then 103 (low similarity despite 9.6 GPA)
        expected_ids = [102, 101, 103]
        print("Query:", query)
        for r in res["results"]:
            m_4dp, m_pct = manual_scores[r["candidate_id"]]
            print(
                f"Rank #{r['rank']} | ID={r['candidate_id']} ({r['name']}) | "
                f"Paper={m_pct}% ({m_4dp}) | Live={r['similarity_pct']}% ({r['score_4dp']}) | GPA={r['gpa']}"
            )
            assert m_4dp == r["score_4dp"], f"Score mismatch for {r['candidate_id']}"

        assert live_ids == expected_ids, f"Expected {expected_ids}, got {live_ids}"
        print("PAPER TRACE VERIFIED: 100% MATCH")
        return True


if __name__ == "__main__":
    run_paper_trace()
