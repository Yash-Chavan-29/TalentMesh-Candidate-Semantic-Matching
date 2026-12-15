# TalentMesh — Candidate Semantic Matching System (IDE Build Prompt, `24EBCP302` Theme 2)

> **Product Brand:** **TalentMesh** — *Candidate Semantic Matching System* *(based on Item Matching System)*  
> **Theme:** Theme 2 — Search and Ranking System  
> **Core Question:** *"Why does this result come first — did you decide that, or did the database?"*  
> **Course:** Mini Project — Foundation Integration Course (`24EBCP302`, BCA Semester V, KLE Technological University, Hubballi)  
> **Project Team:** Division A (`01FE24BCA035`, `01FE24BCA030`, `01FE24BCA054`, `01FE24BCA050`) | **Mentor:** Prof. Shivayogi Hublikar  
> **Engine Ownership:**  
> - **Engine 1 — Data & Integrity (DBMS):** Manikanta (`01FE24BCA035`)  
> - **Engine 2 — Logic & Rule (DS & Programming — Team Leader):** Yash (`01FE24BCA030`)  
> - **Engine 3 — Interface & Access (Web Technologies):** Samarth (`01FE24BCA054`)  
> - **Engine 4 — Testing & Validation (SE & SDLC):** Dhruv (`01FE24BCA050`)  
> - **Cross-Cutting:** Object-Oriented Programming (`Candidate`, `Job`, `Embedder`, `Scorer`, `Ranker`, `DatabaseManager`, `API handlers`)  
> **Current Status:** Gate 0 & Gate 1 submissions completed. Ready for **Gate 2 (Design & Interfaces)** → **Gate 3 (Build & Engine Testing)** → **Gate 4 (Validation, Benchmarks & Final Report)**.

---

## 0. Core Objective & Non-Negotiable Constraints

Build a working, verifiable **Candidate Semantic Matching System** for placement officers, recruiters, and students that replaces brittle keyword matching (`SQL LIKE`) and arbitrary insertion-order results with **NLP vector embeddings**, **in-memory cosine similarity scoring**, **deterministic multi-key tie-breaking**, and **rigorous 100 vs. 10,000-row performance benchmarking**.

> **The One-Sentence Rule:**  
> *"Candidates are matched to a job or search query by computing cosine similarity over vector embeddings in application memory and ranked strictly by similarity score (rounded to 4 decimal places), then higher GPA, earlier graduation year, and lower candidate ID—never by SQL `LIKE` or database row order."*

### Mandatory Course & Engineering Guardrails
1. **No `ORDER BY` for Relevance (`T2-02`):** The database MUST NEVER decide the final ranking order. Application code (`Engine 2`) computes similarity scores and executes the deterministic tie-breaker. Even if the database returns candidate rows in `ORDER BY RANDOM()`, the final ranked output MUST be identical (`AC-12`).
2. **Concept Over Keyword (`T2-01`):** Searching `"Backend JavaScript"` MUST surface a candidate whose skills say `"Node.js, Express"` (even when the word `"Backend"` appears nowhere in their profile), while the side-by-side baseline `SQL LIKE` panel shows `0` rows (`AC-01`, `AC-10`).
3. **Zero Marks for Aesthetics:** Keep the UI clean, fast, and diagnostic—prioritize clear similarity percentages (`score * 100`, 1 decimal), side-by-side comparison (Semantic vs. SQL `LIKE` and two ranking modes), designed edge states, and benchmark tables over decorative animations.
4. **Honest Performance Measurement (`T2-03`):** Benchmark **100 vs. 10,000** synthetic records **with and without database indexes** (`AC-08`), measuring query/fetch + scoring + total latency (`< 3.0 s` on 10,000 rows per `NFR-01`), and report honestly when an index helps (e.g., `gpa >= min_gpa` filtering) vs. when it does not (e.g., full-table embedding scans).
5. **100% Synthetic, Anonymized Data (`NFR-02`):** Never use real student personal information; parameterize every SQL query and validate all inputs on the server and DB.
6. **Dated Artifacts & AI Log:** Keep `00_Admin_and_Logs/AI_Usage_Log.md` updated before every gate so every member can explain and defend their own engine across all 4 viva levels (*Basic, Apply, Analyze, Decision*).

---

## 1. Standard Repository Structure (`24EBCP302`)

Follow the exact `24EBCP302` project layout so every Gate 2–4 deliverable maps directly to source files:

```text
TalentMesh_Candidate_Semantic_Matching/
├── PROMPT.md                                  # This IDE build prompt & feature spec
├── ARCHITECTURE.md                            # Complete Gate 2 technical design & contracts
├── requirements.txt                           # FastAPI, Uvicorn, NumPy, pytest, etc.
├── 00_Admin_and_Logs/
│   ├── Team_Engine_Roster.md                  # Locked Engine 1–4 roster (Manikanta, Yash, Samarth, Dhruv)
│   ├── AI_Usage_Log.md                        # Updated before every gate
│   └── Gate_Self_Assessment_Sheets/           # Gate 0–4 Y/P/N sheets
├── 01_Gate0_Problem_Feasibility/              # Completed Gate 0 artifacts
├── 02_Gate1_Requirements_SRS/                 # Completed Gate 1 SRS (FR-01..FR-13, AC-01..AC-12)
├── 03_Gate2_Design_Architecture/              # Gate 2 artifacts (ER, contracts, DS rationale, Integration Map v2)
├── 04_Gate3_Build_and_Engine_Testing/         # Gate 3 artifacts (3-record trace, bypass/random-order proofs, 20 queries)
├── 05_Gate4_Validation_and_Report/            # Gate 4 artifacts (benchmarks, RCA defect log, KPIs, Final Report)
└── src/
    ├── __init__.py
    ├── engine1_db/                            # Member 1: Manikanta (DBMS)
    │   ├── schema.sql                         # 3NF tables: candidate, job_posting, benchmark_run, search_log
    │   ├── indexes.sql                        # Toggleable index scripts (idx_candidate_gpa, idx_candidate_grad_year)
    │   ├── seed_curated.sql                   # Curated demo + 20-query test candidates (incl. Node.js/Backend JS)
    │   ├── synthetic_generator.py             # Deterministic generator for 100 and 10,000 synthetic records (FR-11)
    │   └── db_manager.py                      # OOP DatabaseManager (parameterized SQL, validation, random-order toggle)
    ├── engine2_logic/                         # Member 2: Yash (DS & Programming + OOP)
    │   ├── models.py                          # Candidate, Job, SearchQuery, RankedResult, BenchmarkResult dataclasses + exceptions
    │   ├── embedder.py                        # OOP Embedder (SentenceTransformers all-MiniLM-L6-v2 loaded once + offline fallback)
    │   ├── scorer.py                          # CosineScorer (manual dot-product/norm + vectorized batch check, 4-decimal rounding)
    │   ├── topk_heap.py                       # Hand-built size-K TopKMinHeap + multi-key deterministic comparator
    │   └── ranker.py                          # CandidateRanker (filter, score, Top-K / MergeSort tie-break, two-order comparison)
    ├── engine3_web/                           # Member 3: Samarth (Web Technologies)
    │   ├── app.py                             # Flask server & startup model warm-up (NFR-01)
    │   ├── routes_api.py                      # REST API (/api/search, /api/candidates, /api/jobs, /api/benchmark)
    │   ├── routes_ui.py                       # Dashboard & management views
    │   ├── static/
    │   │   ├── style.css                      # Clean functional layout
    │   │   └── dashboard.js                   # Side-by-side Semantic vs LIKE & order comparison + edge state rendering
    │   └── templates/
    │       ├── base.html
    │       ├── dashboard.html                 # Recruiter search, min-GPA filter, K selector, Semantic vs SQL LIKE panel
    │       ├── records.html                   # Add/Edit Candidates & Job Postings with live input error feedback
    │       └── benchmark.html                 # 100 vs 10,000 x (Indexed vs Unindexed) benchmark runner & results table
    └── engine4_tests/                         # Member 4: Dhruv (SE & SDLC)
        ├── test_queries_20.json               # Fixed 20-query evaluation suite with expected top-5 relevant candidates
        ├── paper_trace_verify.py              # 3-record hand-calculated cosine + tie-break verification script
        ├── benchmark_runner.py                # Automated 4-matrix benchmark (100/10,000 x No-Index/Indexed)
        ├── test_suite.py                      # Automated pytest suite verifying AC-01 through AC-12 & T2-01..T2-03
        └── defect_log_template.md             # RCA Defect Log template (Bug ID, Symptom, Root Cause, Fix, Retest)
```

---

## 2. Complete Feature Specification (FR-01 to FR-13 + Theme 2 Extensions)

### Core Functional Requirements (Gate 1 Baseline)
- **FR-01 — Candidate Management (Engine 1):** Add, edit, and view candidate records with `candidate_id` (unique integer/string key), `name`, `skills`, `summary`, `gpa` (`0.0–10.0`), `graduation_year`, and stored serialized `embedding` vector (`BLOB` / JSON array) + `embedding_dim`.
- **FR-02 — Job Posting Management (Engine 1):** Add, edit, and view job postings with `job_id`, `title`, `required_skills`, `description`, and stored `embedding` vector.
- **FR-03 — Strict Input Validation (Engine 1 & 3):** Reject invalid submissions cleanly without partial saves (`NFR-04`) across both API and DB constraints:
  - `gpa < 0.0` or `gpa > 10.0` → reject (`HTTP 400` + DB `CHECK(gpa >= 0.0 AND gpa <= 10.0)`).
  - Blank/missing required fields (`name`, `skills`, `title`, `required_skills`) → reject (`HTTP 400` + `NOT NULL` / non-empty `CHECK`).
  - Duplicate `candidate_id` or `job_id` → reject (`HTTP 409` / `400` + `PRIMARY KEY`/`UNIQUE`).
  - Empty or whitespace-only search query (when no `job_id` is selected) → reject (`HTTP 400`).
- **FR-04 — NLP Embedding Generation on Write (Engine 1 & 2):** Load the NLP model (`SentenceTransformer('all-MiniLM-L6-v2')`, 384-dim) **once at startup** (`NFR-01`). Whenever a candidate or job is created or edited, `Embedder` computes its normalized embedding vector and persists it atomically with the record (`AC-07`). Include a deterministic offline/local semantic projection fallback (`OfflineSemanticEmbedder` with curated synonym clusters + subword hashing) ONLY as an explicit test/offline fallback if HuggingFace weights are unavailable locally, clearly flagged in metadata so live NLP mode is the default.
- **FR-05 — In-Memory Cosine Similarity Search (Engine 2):** Accept either a free-text query or a selected `job_id` (using its text/stored vector), obtain the query embedding, and compute cosine similarity against all stored candidate embeddings in memory (never SQL `LIKE`).
- **FR-06 — Top-K Relevance Ranking (Engine 2):** Rank candidates by similarity score descending, format as `round(score * 100, 1)` percentage (e.g., `95.0%`), and return the top `K` results (default `K = 10`, configurable via UI/API).
- **FR-07 — Deterministic Multi-Key Tie-Breaker (Engine 2):** Treat similarity scores as equal when identical after **rounding to 4 decimal places** (`round(score, 4)`). Break ties strictly in application code in this exact order (`AC-03`):
  1. Higher `round(similarity, 4)` (descending)
  2. Higher `gpa` (descending, e.g., `8.9` before `8.2`)
  3. Earlier `graduation_year` (ascending, e.g., `2025` before `2026`)
  4. Lower `candidate_id` (ascending)
  - Prove independence from DB ordering via a `randomize_db_order=True` debug/test flag (`SELECT ... ORDER BY RANDOM()`) that must yield the exact same output (`AC-12`).
- **FR-08 — Minimum GPA Combined Filter (Engine 2 & 3):** Allow recruiters to specify `min_gpa` alongside semantic search. Filter out candidates below `min_gpa` while preserving the exact relative ordering of qualifying candidates (`AC-05`).
- **FR-09 — Recruiter Dashboard & Edge Screens (Engine 3):** Display rank (`#1`, `#2`...), `candidate_id`, `name`, `skills`, `gpa`, `graduation_year`, and similarity percentage (`95.0%`), plus explicit designed edge states:
  - **"Nothing Found" screen:** When `min_gpa` or minimum similarity threshold filters out all candidates (or DB has 0 candidates), show clear diagnostic suggestions (e.g., lower `min_gpa` or broaden terms) instead of a blank table.
  - **"Too Many / Capped at Top-K" indicator:** Show `"Showing top K of N matching candidates"` with a control to expand `K`.
- **FR-10 — Side-by-Side Baseline Comparison (Engine 3):** On the same screen, run an equivalent `SQL LIKE '%query%'` search (over `skills` and `summary`) beside the Semantic Search results (`AC-01`, `AC-10`), highlighting candidates **found by Semantic Search that `SQL LIKE` completely missed**. Additionally include a **"Two-Order Comparison"** toggle/panel (Orientation Deck Theme 2 requirement) comparing **Semantic + Tie-Break Order** vs. **Raw DB Insertion Order / Unweighted Keyword Order**.
- **FR-11 — Synthetic Dataset Generator (Engine 1 & 4):** Generate reproducible, anonymized datasets of **100** and **10,000** unique candidate records (plus sample job postings) covering realistic tech stacks (`Node.js`, `Express`, `Backend JavaScript`, `Machine Learning`, `Data Science`, `SQL`, `DBMS`, `React`, `Frontend`, `Docker`, `Cloud`, etc.) with precomputed embeddings (`AC-09`, `NFR-02`).
- **FR-12 — Performance Benchmark Module (Engine 4):** Measure and store execution timings (`db_fetch_ms`, `scoring_ms`, `ranking_ms`, `total_ms`) across the 4-cell matrix:
  - `100` rows — **Without Indexes** vs. **With Indexes** (`idx_candidate_gpa`, `idx_candidate_grad_year`)
  - `10,000` rows — **Without Indexes** vs. **With Indexes**
  Persist benchmark runs in `benchmark_run` table and visualize them in `/benchmark` (`AC-08`, `T2-03`).
- **FR-13 — REST API Endpoints (Engine 3):** Expose JSON endpoints:
  - `POST /api/search` (semantic search + optional `min_gpa`, `top_k`, `job_id`, `compare_like=true`, `randomize_db=false`)
  - `GET /api/candidates`, `POST /api/candidates`, `PUT /api/candidates/<id>`
  - `GET /api/jobs`, `POST /api/jobs`, `PUT /api/jobs/<id>`
  - `POST /api/benchmark/run`, `GET /api/benchmark/history`
  Return `HTTP 200`/`201` on success and structured JSON `HTTP 400`/`404`/`409` on invalid inputs (`AC-11`).

---

## 3. Hand-Built Data Structure & Algorithm Requirements (Engine 2)

To satisfy `24EBCP302`'s *"One structure or algorithm built by hand, and why it was chosen"*:
- **Hand-Built `TopKMinHeap` (`src/engine2_logic/topk_heap.py`):** A custom binary min-heap built from scratch over a Python `list` (no `heapq` or `sorted()` for the top-$K$ selection path) keyed by the inverted deterministic tie-break tuple so the heap root always holds the *weakest* of the current top-$K$ candidates. Scanning $N = 10,000$ candidates keeps complexity at $O(N \log K)$ instead of $O(N \log N)$ full sorting, and pops out the final sorted top-$K$ list cleanly.
- **Hand-Built `merge_sort_candidates()` (fallback/verification comparator):** Also available for full-list deterministic comparison and two-order diagnostics.
- **Cosine Similarity (`src/engine2_logic/scorer.py`):** Implement exact manual dot-product & Euclidean norm calculation (`cosine_manual`) for 3-record paper-trace proof and unit tests, plus a batch-normalized NumPy matrix product (`cosine_batch`) verified to match `cosine_manual` within `1e-6` so 10,000 candidates score in well under `50 ms` (`NFR-01 < 3s`).

---

## 4. Mandatory Verification & Acceptance Checklist (AC-01 to AC-12)

Before declaring the build ready for Gate 3 & Gate 4:
1. **Run `paper_trace_verify.py`:** Hand-verify 3 sample candidates (`Node.js` vs `Backend JavaScript`, plus an equal-score tie pair) against manual cosine + tie-break calculations (`100%` match).
2. **Run `pytest src/engine4_tests/test_suite.py`:** All `AC-01` through `AC-12` pass:
   - `AC-01`: `"Backend JavaScript"` ranks `"Node.js, Express"` in top 10; `SQL LIKE` returns 0 rows.
   - `AC-02`: `95.0%` ranks above `80.0%`.
   - `AC-03`: Tie-break enforces `GPA 8.9 > 8.2`, then `grad_year 2025 < 2026`, then `lower candidate_id`, regardless of insertion order.
   - `AC-04`: 20 identical runs (including identical profiles) produce the exact same `candidate_id` list.
   - `AC-05`: `min_gpa = 8.0` keeps exact relative order subset.
   - `AC-06`: Rejects `GPA 11`, `GPA -1`, blank name, duplicate ID, empty query with zero partial saves.
   - `AC-07`: New candidate/job immediately gets stored embedding of expected dimension and appears in search.
   - `AC-08` & `AC-09`: Synthetic `100` & `10,000` unique records generated; 4 benchmark timings stored; `10,000`-row search `< 3.0 s`.
   - `AC-10` & `AC-11`: Side-by-side comparison works; API returns `200` on valid and `400` on invalid.
   - `AC-12`: Randomizing DB row order (`ORDER BY RANDOM()`) leaves ranked output 100% unchanged.
3. **Run 20-Query Evaluation (`test_queries_20.json`):** Confirm Search Accuracy $\ge 80\%$ (`>= 16/20` queries place the target candidate in top 5).
