"""Comprehensive automated test suite verifying AC-01 through AC-12 & T2-01..T2-03."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.engine1_db.db_manager import DatabaseManager
from src.engine1_db.synthetic_generator import generate_candidates, generate_jobs
from src.engine2_logic.embedder import Embedder
from src.engine2_logic.models import Candidate, ValidationError
from src.engine2_logic.ranker import CandidateRanker
from src.engine2_logic.scorer import CosineScorer
from src.engine3_web.app import create_app
from src.engine4_tests.benchmark_runner import BenchmarkRunner
from src.engine4_tests.paper_trace_verify import run_paper_trace


TESTS_DIR = Path(__file__).resolve().parent


@pytest.fixture()
def env(tmp_path: Path):
    db_path = tmp_path / "test_talentmesh.db"
    app = create_app(db_path=db_path, seed_count=100, auto_seed=True)
    client = TestClient(app)
    return app, client, app.state.db, app.state.embedder, app.state.ranker


def test_paper_trace_matches_100_percent() -> None:
    """Gate 3 A1: 3-record manual cosine & tie-break trace matches live Engine 2."""
    assert run_paper_trace() is True


def test_ac01_concept_over_keyword_nodejs_vs_backend_javascript(env) -> None:
    """AC-01 / T2-01: Searching 'Backend JavaScript' finds 'Node.js, Express' in top 10 while SQL LIKE returns 0."""
    _, _, db, embedder, ranker = env
    res = ranker.search(query_text="Backend JavaScript", top_k=10, compare_like=True, log_search=False)
    top_ids = [r["candidate_id"] for r in res["results"]]
    # Candidate #4 (Kabir Nair: "Node.js, Express, MongoDB, REST API", zero "Backend" text)
    assert 4 in top_ids
    assert len(res["like_baseline"]) == 0


def test_ac02_ranking_order_and_percentage_format(env) -> None:
    """AC-02: Higher similarity ranks first and formats similarity_pct to 1 decimal place."""
    _, _, db, embedder, ranker = env
    db.bulk_replace_candidates(
        [
            Candidate(
                candidate_id=201,
                name="Match Low",
                skills="Figma, UI/UX, Wireframing",
                summary="Product design prototypes.",
                gpa=9.5,
                graduation_year=2025,
                embedding=embedder.encode_to_bytes("Skills: Figma, UI/UX, Wireframing. Summary: Product design prototypes."),
                embedding_dim=embedder.dim,
            ),
            Candidate(
                candidate_id=202,
                name="Match High",
                skills="Backend JavaScript, Node.js, Express, REST API",
                summary="Server-side JS microservices.",
                gpa=8.1,
                graduation_year=2026,
                embedding=embedder.encode_to_bytes("Skills: Backend JavaScript, Node.js, Express, REST API. Summary: Server-side JS microservices."),
                embedding_dim=embedder.dim,
            ),
        ]
    )
    res = ranker.search(query_text="Backend JavaScript", top_k=5, log_search=False)
    assert res["results"][0]["candidate_id"] == 202
    assert res["results"][0]["similarity_pct"] > res["results"][1]["similarity_pct"]
    assert round(res["results"][0]["similarity_pct"], 1) == res["results"][0]["similarity_pct"]


def test_ac03_deterministic_tie_break_order(env) -> None:
    """AC-03 / FR-07: Equal scores break by GPA desc, graduation_year asc (2025 before 2026), candidate_id asc."""
    _, _, db, embedder, ranker = env
    skills = "Python, FastAPI, Docker, PostgreSQL"
    summary = "Backend APIs and relational schemas."
    blob = embedder.encode_to_bytes(f"Skills: {skills}. Summary: {summary}")

    # Insert in reverse GPA order (8.2 before 8.9)
    db.bulk_replace_candidates(
        [
            Candidate(candidate_id=10, name="Tie-LowGPA", branch="BCA", skills=skills, summary=summary, gpa=8.2, graduation_year=2025, embedding=blob, embedding_dim=embedder.dim),
            Candidate(candidate_id=5, name="Tie-HighGPA-2026", branch="BCA", skills=skills, summary=summary, gpa=8.9, graduation_year=2026, embedding=blob, embedding_dim=embedder.dim),
            Candidate(candidate_id=8, name="Tie-HighGPA-2025-ID8", branch="BCA", skills=skills, summary=summary, gpa=8.9, graduation_year=2025, embedding=blob, embedding_dim=embedder.dim),
            Candidate(candidate_id=3, name="Tie-HighGPA-2025-ID3", branch="BCA", skills=skills, summary=summary, gpa=8.9, graduation_year=2025, embedding=blob, embedding_dim=embedder.dim),
        ]
    )
    res = ranker.search(query_text="Python FastAPI PostgreSQL", top_k=4, log_search=False)
    ordered_ids = [r["candidate_id"] for r in res["results"]]
    assert ordered_ids == [3, 8, 5, 10]


def test_ac04_repeatability_20_runs(env) -> None:
    """AC-04 / NFR-04: Running the same query 20 times returns identical candidate_id order."""
    _, _, _, _, ranker = env
    baseline = [r["candidate_id"] for r in ranker.search(query_text="Data Science", top_k=10, log_search=False)["results"]]
    for _ in range(20):
        current = [r["candidate_id"] for r in ranker.search(query_text="Data Science", top_k=10, log_search=False)["results"]]
        assert current == baseline


def test_ac05_min_gpa_filter_preserves_relative_order(env) -> None:
    """AC-05 / FR-08: Filtering by min_gpa >= 8.0 returns a subset in the exact same relative order."""
    _, _, _, _, ranker = env
    unfiltered = ranker.search(query_text="Python SQL", min_gpa=0.0, top_k=100, log_search=False)["results"]
    filtered = ranker.search(query_text="Python SQL", min_gpa=8.0, top_k=100, log_search=False)["results"]

    assert all(r["gpa"] >= 8.0 for r in filtered)
    expected_subset_ids = [r["candidate_id"] for r in unfiltered if r["gpa"] >= 8.0]
    actual_ids = [r["candidate_id"] for r in filtered]
    assert actual_ids == expected_subset_ids


def test_ac06_reject_invalid_inputs_no_partial_saves(env) -> None:
    """AC-06 / FR-03: Reject GPA 11, GPA -1, blank name, duplicate ID, and empty query."""
    _, client, db, _, _ = env
    before = db.count_candidates()

    bad_payloads = [
        {"candidate_id": 9001, "name": "Bad GPA High", "skills": "Python", "gpa": 11.0, "graduation_year": 2025},
        {"candidate_id": 9002, "name": "Bad GPA Low", "skills": "Python", "gpa": -1.0, "graduation_year": 2025},
        {"candidate_id": 9003, "name": "   ", "skills": "Python", "gpa": 8.0, "graduation_year": 2025},
        {"candidate_id": 1, "name": "Duplicate ID", "skills": "Python", "gpa": 8.0, "graduation_year": 2025},
    ]
    for payload in bad_payloads:
        resp = client.post("/api/candidates", json=payload)
        assert resp.status_code in (400, 409)
        assert "error" in resp.json()

    assert db.count_candidates() == before

    # Direct DB CHECK constraint also blocks invalid GPA if API is bypassed
    with pytest.raises(sqlite3.IntegrityError):
        with db._connect() as conn:
            conn.execute(
                "INSERT INTO candidate (candidate_id, name, branch, skills, summary, gpa, graduation_year, embedding, embedding_dim) "
                "VALUES (9999, 'Bypass', 'BCA', 'Python', '', 12.5, 2025, X'0000803F', 1);"
            )

    empty_search = client.post("/api/search", json={"query": "   "})
    assert empty_search.status_code == 400


def test_ac07_new_candidate_and_job_get_embeddings_and_appear_in_search(env) -> None:
    """AC-07 / FR-01, FR-02, FR-04: Created candidate & job get stored vectors and work immediately."""
    _, client, db, embedder, _ = env
    resp_c = client.post(
        "/api/candidates",
        json={
            "candidate_id": 7777,
            "name": "Zara Synthetic",
            "branch": "BCA",
            "skills": "Kubernetes, Terraform, Docker, Cloud",
            "summary": "Infrastructure automation engineer.",
            "gpa": 9.8,
            "graduation_year": 2025,
        },
    )
    assert resp_c.status_code == 201
    assert resp_c.json()["embedding_dim"] == embedder.dim
    assert len(db.get_candidate(7777).embedding) == embedder.dim * 4

    resp_j = client.post(
        "/api/jobs",
        json={
            "job_id": 88,
            "title": "Platform Kubernetes Engineer",
            "required_skills": "Kubernetes, Docker, Terraform",
            "description": "Cloud automation role.",
            "min_gpa": 8.0,
        },
    )
    assert resp_j.status_code == 201
    search_resp = client.post("/api/search", json={"job_id": 88, "min_gpa": 8.0, "top_k": 5})
    assert search_resp.status_code == 200
    ids = [r["candidate_id"] for r in search_resp.json()["results"]]
    assert 7777 in ids


def test_ac08_ac09_synthetic_scale_and_10k_benchmark_under_3_seconds(tmp_path: Path) -> None:
    """AC-08, AC-09, FR-11, FR-12, NFR-01, T2-03: 100 & 10,000 synthetic rows + 4-matrix benchmark < 3s."""
    embedder = Embedder()
    db = DatabaseManager(tmp_path / "bench.db")
    c100 = generate_candidates(100, embedder)
    assert len({c.candidate_id for c in c100}) == 100

    runner = BenchmarkRunner(db, embedder)
    report = runner.run_matrix(query_text="Backend JavaScript", min_gpa=8.0, sizes=[100, 10000], restore_original=False)
    assert len(report["runs"]) == 4
    assert report["nfr01_all_under_3000ms"] is True
    assert db.count_candidates() == 10000
    assert len(db.list_benchmarks(limit=10)) == 4


def test_ac10_ac11_rest_api_and_side_by_side_comparison(env) -> None:
    """AC-10, AC-11, FR-10, FR-13: Valid search returns 200 with scores + LIKE comparison; invalid returns 400."""
    _, client, _, _, _ = env
    ok = client.post("/api/search", json={"query": "Backend JavaScript", "min_gpa": 0.0, "top_k": 10})
    assert ok.status_code == 200
    body = ok.json()
    assert len(body["results"]) == 10
    assert len(body["like_baseline"]) == 0
    assert body["rescued_by_semantic"] == 10

    bad = client.post("/api/search", json={"query": "", "min_gpa": 12.0})
    assert bad.status_code == 400
    assert "error" in bad.json()


def test_ac12_random_db_order_produces_identical_ranking(env) -> None:
    """AC-12 / T2-02: Randomizing SQL row order (ORDER BY RANDOM()) leaves ranked output 100% unchanged."""
    _, _, _, _, ranker = env
    normal = [r["candidate_id"] for r in ranker.search(query_text="Data Science", top_k=10, randomize_db_order=False, log_search=False)["results"]]
    for _ in range(5):
        shuffled = [r["candidate_id"] for r in ranker.search(query_text="Data Science", top_k=10, randomize_db_order=True, log_search=False)["results"]]
        assert shuffled == normal


def test_twenty_query_evaluation_accuracy_above_80_percent(env) -> None:
    """Orientation Deck Theme 2 KPI: >= 80% (16/20) queries place relevant candidate in top 5."""
    _, _, _, _, ranker = env
    queries = json.loads((TESTS_DIR / "test_queries_20.json").read_text(encoding="utf-8"))
    hits = 0
    for q in queries:
        res = ranker.search(query_text=q["query"], top_k=5, log_search=False)
        token = q["expected_skill_token"].lower()
        if any(token in r["skills"].lower() for r in res["results"]):
            hits += 1
    assert hits >= 16, f"Expected >= 16/20 hits, got {hits}/20"


def test_frontend_static_assets_and_overview_endpoint(env) -> None:
    """Engine 3 UI smoke check: User & Admin HTML, Apple CSS, JS, and /api/overview serve cleanly."""
    _, client, _, _, _ = env
    html_resp = client.get("/")
    assert html_resp.status_code == 200
    assert "TalentMesh" in html_resp.text
    assert 'data-theme="light"' in html_resp.text

    admin_resp = client.get("/admin")
    assert admin_resp.status_code == 200
    assert "Admin Console" in admin_resp.text

    assert client.get("/static/apple.css").status_code == 200
    assert client.get("/static/user.js").status_code == 200
    assert client.get("/static/admin.js").status_code == 200

    ov = client.get("/api/overview")
    assert ov.status_code == 200
    assert ov.json()["total_candidates"] == 100
    assert ov.json()["total_jobs"] == 8


def test_user_detailed_profile_auto_id_and_admin_auth(env) -> None:
    """Verify User detailed profile auto-ID creation, top listing, job matching, and Admin login."""
    _, client, _, _, _ = env
    assert client.get("/api/admin/session").json()["authenticated"] is False
    assert client.post("/api/admin/login", json={"username": "admin", "password": "wrong"}).status_code == 401
    assert client.post("/api/admin/login", json={"username": "admin", "password": "talentmesh2026"}).status_code == 200
    assert client.get("/api/admin/session").json()["authenticated"] is True

    r = client.post(
        "/api/candidates",
        json={
            "name": "Riya Deshmukh",
            "email": "riya@kletech.ac.in",
            "branch": "BCA",
            "gpa": 9.1,
            "graduation_year": 2026,
            "experience_months": 6,
            "headline": "Backend JavaScript Developer",
            "skills": "Node.js, Express, REST API, PostgreSQL",
            "languages": "JavaScript, Python, SQL",
            "frameworks": "Express, FastAPI, Docker",
            "projects": "Campus placement API with JWT",
            "certifications": "AWS Cloud Practitioner",
            "portfolio_url": "https://github.com/riya-dev",
            "summary": "Focused on reliable backend APIs.",
            "is_synthetic": 0,
        },
    )
    assert r.status_code == 201
    cid = r.json()["candidate_id"]
    top_cand = client.get("/api/candidates?limit=10").json()["items"][0]
    assert top_cand["candidate_id"] == cid
    assert top_cand["headline"] == "Backend JavaScript Developer"

    mr = client.post("/api/user/match-jobs", json={"candidate_id": cid})
    assert mr.status_code == 200
    assert len(mr.json()["matches"]) == 8


def test_realtime_delete_candidate_and_job(env) -> None:
    """Verify real-time DELETE /api/candidates/{id} and DELETE /api/jobs/{id}."""
    _, client, db, _, _ = env
    client.post(
        "/api/candidates",
        json={
            "candidate_id": 8888,
            "name": "Temp Candidate",
            "skills": "Python, FastAPI",
            "summary": "Temporary test record.",
            "gpa": 8.5,
            "graduation_year": 2025,
        },
    )
    assert client.delete("/api/candidates/8888").status_code == 200
    assert client.get("/api/candidates/8888").status_code == 404
    assert client.delete("/api/candidates/8888").status_code == 404

    client.post(
        "/api/jobs",
        json={
            "job_id": 999,
            "title": "Temp Job",
            "required_skills": "Python",
            "description": "Temp",
            "min_gpa": 7.0,
        },
    )
    assert client.delete("/api/jobs/999").status_code == 200
    assert client.delete("/api/jobs/999").status_code == 404
