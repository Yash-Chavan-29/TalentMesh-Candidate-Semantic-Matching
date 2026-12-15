# System Architecture & Detailed Design — TalentMesh (Candidate Semantic Matching System)

> **Course:** `24EBCP302` Mini Project (BCA Semester V — KLE Technological University, Hubballi)  
> **Product Brand:** **TalentMesh** (Division A) | **Faculty Mentor:** Prof. Shivayogi Hublikar  
> **Theme 2 — Search and Ranking System:** *"Why does this result come first — did you decide that, or did the database?"*  
> **Gate Target:** Gate 2 (Technical Design & Interfaces) and implementation blueprint for Gates 3–4.

---

## 1. Four-Engine Modular Architecture & Ownership

Each engine has strict responsibilities, explicit data contracts, and dedicated code ownership—cross-cut by Object-Oriented Programming (`Candidate`, `Job`, `Embedder`, `Scorer`, `Ranker`, `DatabaseManager`, API handlers).

```text
+-----------------------------------------------------------------------------+
|                     USERS (Recruiter / Placement Officer / Student)         |
+--------------------------------------+--------------------------------------+
                                       | HTTP (HTML UI & JSON REST API)
                                       v
+-----------------------------------------------------------------------------+
| ENGINE 3: INTERFACE & ACCESS (Web Technologies — Samarth / 01FE24BCA054)    |
|  - app.py (FastAPI): /api/search, /api/candidates, /api/jobs, /api/benchmark |
|  - Input shape validation (HTTP 400 on empty query / bad payload)           |
|  - Light/Dark UI: Semantic vs SQL LIKE panel, Two-Order Compare, Drawers    |
+--------------------------------------+--------------------------------------+
                                       | Structured SearchRequest / Record DTO
                                       v
+-----------------------------------------------------------------------------+
| ENGINE 2: LOGIC & RULE (DS & Programming + OOP — Yash / 01FE24BCA030)       |
|  - Embedder (embedder.py): Loads SentenceTransformer once at startup;         |
|    encodes query/candidate/job text into L2-normalized float vectors        |
|  - CosineScorer (scorer.py): Computes cosine similarity in memory;          |
|    rounds to 4 decimal places for tie-equality                              |
|  - TopKMinHeap + CandidateRanker (topk_heap.py, ranker.py):                 |
|    Applies min_gpa filter, hand-built Top-K heap & deterministic tie-break: |
|    (-round(score, 4), -gpa, grad_year, candidate_id)                        |
+--------------------------------------+--------------------------------------+
                                       | Parameterized SQL (NO ORDER BY rank!)
                                       v
+-----------------------------------------------------------------------------+
| ENGINE 1: DATA & INTEGRITY (DBMS — Manikanta / 01FE24BCA035)                |
|  - DatabaseManager (db_manager.py): SQLite connection, FK/CHECK guards      |
|  - Tables: candidate, job_posting, benchmark_run, search_log                |
|  - Toggleable B-Tree Indexes: idx_candidate_gpa, idx_candidate_grad_year    |
|  - synthetic_generator.py: Generates 100 and 10,000 unique synthetic rows   |
+-----------------------------------------------------------------------------+

+-----------------------------------------------------------------------------+
| ENGINE 4: TESTING & VALIDATION (SE & SDLC — Dhruv / 01FE24BCA050)           |
|  - test_suite.py (AC-01..AC-12) + test_queries_20.json (20-query accuracy)  |
|  - paper_trace_verify.py (3-record hand calculation vs live output)         |
|  - benchmark_runner.py (100 vs 10,000 rows x Unindexed vs Indexed)          |
+-----------------------------------------------------------------------------+
```

### OOP Class Responsibilities (Cross-Cutting Subject #5)
| Class | Module | Responsibility | Error Handling |
| :--- | :--- | :--- | :--- |
| `Candidate` / `Job` | `engine2_logic/models.py` | Immutable/validated domain models with `to_embedding_text()` | Raises `ValidationError` on bad GPA (`<0` or `>10`), blank fields |
| `DatabaseManager` | `engine1_db/db_manager.py` | Parameterized CRUD, bulk synthetic insert, `LIKE` baseline query, index toggle | Raises `DuplicateRecordError` (409), `ValidationError` (400), `EntityNotFoundError` (404) |
| `Embedder` | `engine2_logic/embedder.py` | Startup model singleton (`all-MiniLM-L6-v2`) producing 384-d float32 vectors | Raises `EmbeddingError` on empty text; logs active model mode |
| `CosineScorer` | `engine2_logic/scorer.py` | Manual dot-product/norm & batch NumPy cosine similarity (`round(s, 4)`) | Handles zero-norm vectors safely (`0.0` instead of `ZeroDivisionError`) |
| `TopKMinHeap` | `engine2_logic/topk_heap.py` | Hand-built size-$K$ binary min-heap using inverted tie-break key | Handles `K <= 0` (`ValidationError`), `N == 0` (returns `[]`) |
| `CandidateRanker` | `engine2_logic/ranker.py` | Orchestrates `min_gpa` filter + scoring + `TopKMinHeap` + two-order comparison | Returns empty list + diagnostic metadata when 0 candidates qualify |
| `BenchmarkRunner` | `engine4_tests/benchmark_runner.py` | Measures `db_fetch_ms`, `scoring_ms`, `ranking_ms`, `total_ms` across 4 scenarios | Stores runs in `benchmark_run` and restores original DB state cleanly |

---

## 2. Normalized ER Schema & Index Strategy (Engine 1)

All tables use SQLite 3 (3NF) with strict `CHECK` and `NOT NULL` constraints to block invalid records at the storage boundary (`FR-03`, `NFR-02`).

| Table | Primary Key | Columns & Constraints | Normalization & Design Rationale |
| :--- | :--- | :--- | :--- |
| `candidate` | `candidate_id` (`INTEGER PRIMARY KEY`) | `name TEXT NOT NULL CHECK(length(trim(name)) > 0)`, `skills TEXT NOT NULL CHECK(length(trim(skills)) > 0)`, `summary TEXT NOT NULL`, `gpa REAL NOT NULL CHECK(gpa >= 0.0 AND gpa <= 10.0)`, `graduation_year INTEGER NOT NULL CHECK(graduation_year BETWEEN 2000 AND 2040)`, `embedding BLOB NOT NULL`, `embedding_dim INTEGER NOT NULL CHECK(embedding_dim > 0)`, `is_synthetic INTEGER NOT NULL DEFAULT 1`, `created_at TEXT NOT NULL` | Stores each candidate and precomputed vector embedding (`float32` bytes) once; `CHECK` enforces `0.0 <= gpa <= 10.0` and non-empty fields even on direct SQL writes. |
| `job_posting` | `job_id` (`INTEGER PRIMARY KEY`) | `title TEXT NOT NULL CHECK(length(trim(title)) > 0)`, `required_skills TEXT NOT NULL CHECK(length(trim(required_skills)) > 0)`, `description TEXT NOT NULL`, `min_gpa REAL NOT NULL DEFAULT 0.0 CHECK(min_gpa >= 0.0 AND min_gpa <= 10.0)`, `embedding BLOB NOT NULL`, `embedding_dim INTEGER NOT NULL CHECK(embedding_dim > 0)`, `created_at TEXT NOT NULL` | Separates job requirements from candidate profiles; stores precomputed job vector so matching a job posting needs zero re-encoding. |
| `benchmark_run` | `run_id` (`INTEGER PRIMARY KEY AUTOINCREMENT`) | `dataset_size INTEGER NOT NULL CHECK(dataset_size > 0)`, `indexed INTEGER NOT NULL CHECK(indexed IN (0, 1))`, `min_gpa_applied REAL`, `db_fetch_ms REAL NOT NULL`, `scoring_ms REAL NOT NULL`, `ranking_ms REAL NOT NULL`, `total_ms REAL NOT NULL`, `created_at TEXT NOT NULL` | Persists 100 vs. 10,000 × (Unindexed vs. Indexed) benchmark runs for Gate 3/4 inspection (`FR-12`, `T2-03`). |
| `search_log` | `log_id` (`INTEGER PRIMARY KEY AUTOINCREMENT`) | `query_text TEXT NOT NULL`, `min_gpa REAL`, `top_k INTEGER NOT NULL`, `semantic_count INTEGER NOT NULL`, `like_count INTEGER NOT NULL`, `total_ms REAL NOT NULL`, `created_at TEXT NOT NULL` | Records search telemetry and Semantic vs. `LIKE` recall counts for evaluation. |

### Index Strategy & `T2-03` Experiment Design
- **Toggleable Indexes (`indexes.sql`):**
  - `CREATE INDEX IF NOT EXISTS idx_candidate_gpa ON candidate(gpa);`
  - `CREATE INDEX IF NOT EXISTS idx_candidate_grad_year ON candidate(graduation_year);`
- **Why this tests `T2-03` honestly:**
  - When `min_gpa` is specified (e.g., `WHERE gpa >= 8.0`), `idx_candidate_gpa` reduces rows scanned in SQLite before vectors load into Engine 2.
  - When `min_gpa` is `0.0` / unfiltered, every candidate embedding must be read for in-memory cosine similarity, so B-tree indexes do **not** significantly speed up full-vector scans—and the benchmark report documents both behaviors transparently.

---

## 3. Engine Interface Contracts (Including Empty & Error Payloads)

| Interface | Request / Call Payload | Success Response | Empty / Invalid / Error Response |
| :--- | :--- | :--- | :--- |
| **`E3 -> E2`**<br>`POST /api/search` → `ranker.search(query_text, job_id, min_gpa, top_k, randomize_db)` | `{ "query": "Backend JavaScript", "min_gpa": 7.5, "top_k": 10, "randomize_db": false }` | `HTTP 200`:<br>`{ "query": "Backend JavaScript", "total_candidates_scanned": 100, "qualified_count": 42, "results": [ { "rank": 1, "candidate_id": 12, "name": "Candidate-012", "skills": "Node.js, Express, REST", "gpa": 8.9, "graduation_year": 2025, "similarity_pct": 84.6, "raw_score_4dp": 0.8461 } ], "like_baseline": [...], "timings_ms": { "embed": 6.2, "db_fetch": 1.8, "scoring": 2.1, "ranking": 0.4, "total": 10.5 } }` | - Blank query & no `job_id` → `HTTP 400`: `{ "error": "Search query or job_id is required" }`<br>- `min_gpa` outside `0..10` or `top_k < 1` → `HTTP 400`: `{ "error": "min_gpa must be between 0.0 and 10.0" }`<br>- `0` candidates pass `min_gpa` → `HTTP 200`: `{ "results": [], "empty_state": "NO_MATCHES_AFTER_FILTER", "message": "No candidates met min_gpa >= 9.9. Try lowering the GPA filter." }` |
| **`E3 -> E1/E2`**<br>`POST /api/candidates` | `{ "candidate_id": 105, "name": "Synth-105", "skills": "Node.js, PostgreSQL", "summary": "Built REST APIs", "gpa": 8.7, "graduation_year": 2025 }` | `HTTP 201`:<br>`{ "candidate_id": 105, "embedding_dim": 384, "status": "CREATED" }` | - `gpa: 11` or `-1` → `HTTP 400`: `{ "error": "GPA must be between 0.0 and 10.0" }` (nothing saved)<br>- Blank `name` → `HTTP 400`: `{ "error": "name cannot be empty" }`<br>- Existing `candidate_id` → `HTTP 409`: `{ "error": "Duplicate candidate_id: 105" }` |
| **`E2 -> E1`**<br>`db_manager.fetch_candidates(min_gpa, randomize_order)` | `min_gpa=8.0, randomize_order=True` | List of `(candidate_id, name, skills, summary, gpa, graduation_year, embedding_bytes)` | - Empty table → returns `[]`; Engine 2 returns `{ "results": [], "empty_state": "EMPTY_DATASET" }` without crashing |
| **`E3 -> E4`**<br>`POST /api/benchmark/run` | `{ "sizes": [100, 10000], "query": "Backend JavaScript", "min_gpa": 8.0 }` | `HTTP 200`:<br>`{ "runs": [ { "size": 100, "indexed": false, "total_ms": ... }, { "size": 100, "indexed": true, ... }, { "size": 10000, "indexed": false, ... }, { "size": 10000, "indexed": true, ... } ], "nfr01_under_3000ms": true }` | - Synthetic dataset not seeded → auto-generates or returns `HTTP 400` with explicit setup error |

---

## 4. Core Algorithms, Hand-Built DS & Deterministic Ranking (Engine 2)

### 4.1 Similarity Scoring & 4-Decimal Equality
1. Each candidate text is formatted consistently as:  
   `f"Skills: {skills}. Summary: {summary}"`  
   and encoded once on insert/edit into an L2-normalized vector $\mathbf{v} \in \mathbb{R}^{384}$.
2. A search query (or job text `f"Title: {title}. Required skills: {required_skills}. Description: {description}"`) is encoded into $\mathbf{q} \in \mathbb{R}^{384}$.
3. Cosine similarity is computed in memory:
   $$\text{sim}(\mathbf{q}, \mathbf{v}) = \frac{\mathbf{q} \cdot \mathbf{v}}{\|\mathbf{q}\| \, \|\mathbf{v}\|}$$
4. **Precision & Display Rule (Gate 1 Definition):**
   - **Tie comparison key:** `score_4dp = round(sim, 4)` (scores equal to 4 decimal places trigger tie-breaking).
   - **UI display score:** `similarity_pct = round(sim * 100.0, 1)` (clamped to `[0.0, 100.0]`).

### 4.2 Hand-Built `TopKMinHeap` & Deterministic Tie-Break (`T2-02`, `AC-03`)
- **Priority / Rank Order (Best Candidate):**
  1. Highest `score_4dp` (`-score_4dp` ascending)
  2. Highest `gpa` (`-gpa` ascending)
  3. Earliest `graduation_year` (`graduation_year` ascending, e.g., `2025` before `2026`)
  4. Lowest `candidate_id` (`candidate_id` ascending)
- **Why `TopKMinHeap` over Full `ORDER BY` or Full Sort:**
  - `TopKMinHeap` stores at most $K$ items using the **reverse** comparator so the *worst* candidate in the top-$K$ sits at `heap[0]`.
  - For each of the $N$ candidates (`N = 10,000`, `K = 10`): if `len(heap) < K`, push (`O(log K)`); else if candidate strictly beats `heap[0]` under the 4-key comparator, replace root and `_sift_down(0)` (`O(log K)`).
  - Total selection complexity is $O(N \log K)$ instead of $O(N \log N)$, using $O(K)$ auxiliary heap space, and guarantees **zero dependence on database row order** (`AC-12`).
- **Two-Order Comparison Panel (Theme 2 Orientation Requirement):**
  - Displays **Order A (Primary):** Semantic Score + Deterministic Tie-Break (`TopKMinHeap`) side-by-side against **Order B (Baseline):** Raw SQL `LIKE` / Database Insertion Order (or Unweighted Keyword Overlap), explicitly explaining why each candidate moved up or down.

---

## 5. Level-1 Data Flow Diagram (DFD)

```text
[Recruiter / Placement Officer]
   |
   +--(1. Add/Edit Candidate/Job)--> (P1: Validate & Encode) --> [D1: candidate / D2: job_posting]
   |                                        |
   |                                 (Embedder.encode)
   |
   +--(2. Search Query + min_gpa + K)--> (P2: Fetch Candidate Vectors) <--- [D1: candidate]
   |                                           |
   |                                    (Unordered / Random Rows)
   |                                           v
   |                                     (P3: Score & Rank in Memory)
   |                                      - CosineScorer
   |                                      - min_gpa filter
   |                                      - TopKMinHeap + 4-key tie-break
   |                                           |
   |                                           +--> (P4: SQL LIKE Baseline) <--- [D1: candidate]
   |                                           |
   +<--(Ranked Results + LIKE Comparison)------+--> [D4: search_log]
   |
[System Evaluator] --(3. Run 100/10k Benchmark)--> (P5: Benchmark Engine) <---> [D1, D3: benchmark_run]
```

---

## 6. Integration Map v2 (Subject-to-File Traceability)

| Foundational Subject | Exact File(s) in `src/` | Concept Demonstrated |
| :--- | :--- | :--- |
| **1. Database Management Systems** | `src/engine1_db/schema.sql`, `indexes.sql`, `seed_curated.sql`, `db_manager.py` | 3NF tables, `CHECK` constraints (`gpa 0..10`, non-empty fields), `BLOB` vector persistence, parameterized SQL, B-tree index benchmarking (`idx_candidate_gpa`) |
| **2. Data Structures & Programming** | `src/engine2_logic/topk_heap.py`, `scorer.py`, `ranker.py` | Hand-built size-$K$ `TopKMinHeap`, custom 4-key tie-break comparator, manual vs. vectorized cosine similarity |
| **3. Web Technologies** | `src/engine3_web/app.py`, `static/index.html`, `static/styles.css`, `static/app.js` | FastAPI REST JSON API (`HTTP 200/201/400/404/409`), scrollable Light/Dark dashboard, `min_gpa` + `K` controls, side-by-side Semantic vs. SQL `LIKE` panel, candidate drawer & edge views |
| **4. Software Engineering & SDLC** | `src/engine4_tests/test_suite.py`, `test_queries_20.json`, `paper_trace_verify.py`, `benchmark_runner.py` | `AC-01..AC-12` automated tests, 20-query accuracy suite ($\ge 80\%$), 3-record paper trace, 100 vs. 10,000 × (Unindexed/Indexed) timing harness |
| **5. Object-Oriented Programming** | `src/engine2_logic/models.py`, `embedder.py`, `scorer.py`, `ranker.py`, `src/engine1_db/db_manager.py` | Single-responsibility classes (`Candidate`, `Job`, `Embedder`, `CosineScorer`, `TopKMinHeap`, `CandidateRanker`, `DatabaseManager`) with typed dataclasses & custom exceptions |
