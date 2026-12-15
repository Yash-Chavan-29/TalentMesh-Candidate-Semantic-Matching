# Gate 2 / Review 3 — Technical Design & Interfaces (`03_Gate2_Design_Architecture`)

> **Project:** Candidate Semantic Matching System (`TalentMesh`) · **Theme 2: Search and Ranking System**  
> **Lead:** All 4 Members (Engine 1: Manikanta, Engine 2: Yash, Engine 3: Samarth, Engine 4: Dhruv)  
> **Note:** Full diagrams and schema specifications are also maintained in [ARCHITECTURE.md](../../ARCHITECTURE.md) and rendered live in the **Architecture** tab.

---

## A1. Four-Engine Modular Architecture & OOP Responsibilities
- **Engine 3 (`src/engine3_web/app.py`, `static/*`):** Receives HTTP requests (`POST /api/search`, `POST /api/candidates`, `POST /api/jobs`, `POST /api/benchmark/run`), validates shapes, and renders results side by side with `SQL LIKE`.
- **Engine 2 (`src/engine2_logic/`):** Loads `Embedder` once at startup (`128-d` L2-normalized vectors), computes cosine similarity in memory (`CosineScorer`), and ranks via hand-built `TopKMinHeap` with deterministic 4-key tie-breaking.
- **Engine 1 (`src/engine1_db/`):** Persists 3NF tables (`candidate`, `job_posting`, `benchmark_run`, `search_log`) with `CHECK` constraints and toggleable B-tree indexes (`idx_candidate_gpa`, `idx_candidate_grad_year`).
- **Engine 4 (`src/engine4_tests/`):** Verifies `AC-01`–`AC-12`, 20-query recall (`>= 80%`), 3-record paper trace, and 100 vs. 10,000 benchmarks.

## A2. Normalized ER Schema & Engine Interface Contracts
- **Tables (3NF):** `candidate` (`PK candidate_id`, `CHECK(gpa >= 0.0 AND gpa <= 10.0)`, `embedding BLOB`), `job_posting` (`PK job_id`, `CHECK(min_gpa >= 0.0 AND min_gpa <= 10.0)`), `benchmark_run` (`PK run_id`), `search_log` (`PK log_id`).
- **Empty / Error Contracts:**
  - Empty query & no `job_id` → `HTTP 400 { "error": "Search query or valid job_id is required." }`
  - `gpa` outside `0.0–10.0` → `HTTP 400` + DB `CHECK` constraint refusal (`sqlite3.IntegrityError`).
  - Duplicate `candidate_id` → `HTTP 409 { "error": "Duplicate candidate_id: ..." }`.
  - `0` candidates pass `min_gpa` → `HTTP 200 { "results": [], "empty_state": "NO_MATCHES_AFTER_FILTER" }`.

## A3. Core Logic, Hand-Built DS Rationale & Theme 2 Rules
1. **Why `TopKMinHeap` over `ORDER BY` or full `sorted()`:**
   - SQL `ORDER BY` cannot rank by runtime cosine similarity to an arbitrary query vector without scanning/sorting in DB, and violates `T2-02`.
   - Full `sorted()` over $N = 10,000$ takes $O(N \log N)$, whereas our hand-built size-$K$ binary min-heap (`src/engine2_logic/topk_heap.py`, built without `heapq`) maintains the top $K$ in $O(N \log K)$ time and $O(K)$ memory.
2. **Theme 2 Tie-Break Tuple (`rank_priority_key`):**
   `(-round(similarity, 4), -gpa, graduation_year, candidate_id)` — higher 4-decimal cosine score, then higher GPA, then earlier graduation year (`2025` before `2026`), then lower `candidate_id`.

## A4. Requirement Traceability Matrix (RTM v2)

| FR / Req | Engine Owner | Design Artifact / Code File | Verified By |
| :--- | :--- | :--- | :--- |
| `FR-01`, `FR-03` | E1 (Manikanta) | `schema.sql`, `db_manager.py` | `AC-06`, `AC-07` |
| `FR-02`, `FR-04` | E1 + E2 | `embedder.py`, `db_manager.py` | `AC-07` |
| `FR-05`–`FR-07`, `T2-01`, `T2-02` | E2 (Yash) | `scorer.py`, `topk_heap.py`, `ranker.py` | `AC-01`–`AC-04`, `AC-12` |
| `FR-08`–`FR-10`, `FR-13` | E3 (Samarth) | `app.py`, `static/index.html`, `app.js` | `AC-05`, `AC-10`, `AC-11` |
| `FR-11`, `FR-12`, `T2-03` | E4 (Dhruv) | `synthetic_generator.py`, `benchmark_runner.py` | `AC-08`, `AC-09`, 20-query suite |
