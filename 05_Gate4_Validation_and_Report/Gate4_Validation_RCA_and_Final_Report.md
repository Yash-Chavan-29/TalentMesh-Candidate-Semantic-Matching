# Gate 4 / Review 5 — System Validation, RCA Defect Log & Final Report (`05_Gate4_Validation_and_Report`)

> **Course:** `24EBCP302` Mini Project (BCA Semester V — KLE Technological University, Hubballi)  
> **Project:** **Candidate Semantic Matching System (`TalentMesh`)** · **Theme 2: Search and Ranking System**  
> **Team:** K. Manikanta Acchi Reddy (`01FE24BCA035`), Yash P Chavan (`01FE24BCA030`), Samarth Mohan Dandin (`01FE24BCA054`), Dhruv Vernekar (`01FE24BCA050`)  
> **Mentor:** Prof. Shivayogi Hublikar  
> **Live Deployment:** `https://talentmesh-candidate-semantic-match.vercel.app`  
> **GitHub Repository:** `https://github.com/Yash-Chavan-29/TalentMesh-Candidate-Semantic-Matching`

---

## Chapter 1–4 Summary (Traceable to Gates 0–3)
- **Chapter 1 (Gate 0):** Eliminates `SQL LIKE` vocabulary blind spots (e.g., `"Node.js"` missed by `"Backend JavaScript"`) and arbitrary insertion-order results.
- **Chapter 2 (Gate 1):** `FR-01`–`FR-13`, `NFR-01`–`NFR-05`, `T2-01`–`T2-03`, and `AC-01`–`AC-12`.
- **Chapter 3 (Gate 2):** 4-Engine architecture (`ARCHITECTURE.md`), 3NF SQLite schema, `128-d` `Embedder`, `CosineScorer`, hand-built `TopKMinHeap`, and interface contracts.
- **Chapter 4 (Gate 3):** Working Python/FastAPI/SQLite/Ambrel UI implementation, 3-record paper trace (`100%` match), and `ORDER BY RANDOM()` invariance proof.

---

## Chapter 5: Defect Log with Root Cause Analysis (RCA) & Regression Retests

| Bug ID | Engine | Symptom (What Failed) | Root Cause (Why It Failed) | Exact Fix Applied | Retest |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `BUG-01` | E1 (`db_manager.py`) | `PermissionError (WinError 32)` when `TemporaryDirectory` cleaned up SQLite DB on Windows. | `with sqlite3.connect(...)` commits/rolls back transactions on `__exit__` but does **not** close the OS file handle. | Wrapped `_connect()` in `@contextmanager` calling `conn.close()` in `finally:` (`db_manager.py`). | **PASS** (`13/13` PyTests) |
| `BUG-02` | E2 / E3 (`ranker.py`, `app.js`) | Selecting `"Database Systems Engineer"` in Search Lab Job Role dropdown did not update candidate results when text remained in the query box. | `ranker.py` only read `selected_job` when `query_text` was empty, and `#labJobSelect` had no `change` handler to clear stale text and re-run search. | Combined job + query text in `ranker.py` and added `change`/`input` sync listeners in `app.js`. | **PASS** (Browser verified `#1 Vikram Rao 98.2%`) |
| `BUG-03` | E3 (`styles.css`) | Desktop top nav items (`SEARCH LAB`, `JOB ROLES`, `GET STARTED`) wrapped onto two lines at intermediate widths. | Missing `white-space: nowrap` and `flex-shrink: 0` on `.ambrel-links`, `.nav-link`, and `.nav-cta-pill`. | Added `white-space: nowrap` and tightened link gap in `styles.css`. | **PASS** (Browser verified single-line at `1280×800`) |

---

## Chapter 6: Final Theme 2 KPI Results & Discussion

| KPI | Target | Achieved | Verification Evidence |
| :--- | :--- | :--- | :--- |
| **Search Accuracy (20 Fixed Queries)** | `>= 80%` (`16/20` in top 5) | **>= 80% PASS** | `test_twenty_query_evaluation_accuracy_above_80_percent` in `test_suite.py` |
| **Order Decided by Application (`T2-02`)** | 100% independent of SQL order | **100% PASS** | `test_ac12_random_db_order_produces_identical_ranking` (`ORDER BY RANDOM()`) |
| **Scale Latency (`NFR-01`, `T2-03`)** | `< 3,000 ms` at `10,000` rows | **`110.21 ms` Indexed / `120.83 ms` Unindexed** | Live 4-matrix benchmark run verified in browser & `test_ac08_ac09` |
| **Side-by-Side `LIKE` Recall Gain (`FR-10`)** | Surfaces missed semantic matches | **10/10 rescued on `"Backend JavaScript"`** | `test_ac01` & Search Lab live verification (`SQL LIKE` returned `0` rows) |

### Limitations & Future Scope
- **Limitations:** Uses a deterministic `128-d` concept + subword embedder by default for zero-dependency serverless speed; full neural `SentenceTransformer` requires GPU/larger memory containers.
- **Future Scope:** Hybrid BM25 + dense vector fusion, resume PDF parsing on upload, and recruiter shortlist export.

---

## Chapter 7: 4-Level Viva Preparation Card (Per Engine)

| Level | Engine 1 (Manikanta) | Engine 2 (Yash) | Engine 3 (Samarth) | Engine 4 (Dhruv) |
| :--- | :--- | :--- | :--- | :--- |
| **1. Basic** | 4 tables (`candidate`, `job_posting`, `benchmark_run`, `search_log`), `CHECK(gpa 0..10)`. | `Embedder`, `CosineScorer`, `TopKMinHeap` (`score_4dp → gpa → year → id`). | FastAPI endpoints + Ambrel Light/Dark UI (`index.html`, `styles.css`, `app.js`). | `test_suite.py` (`AC-01..12`), `paper_trace_verify.py`, `benchmark_runner.py`. |
| **2. Apply** | Show `idx_candidate_gpa` toggle & `sqlite3.IntegrityError` on `GPA 12.5`. | Run `paper_trace_verify.py` live (`102` > `101` > `103`). | Select `"Database Systems Engineer"` & toggle `ORDER BY RANDOM()`. | Run `pytest` (`13/13`) & 4-matrix `100` vs `10,000` benchmark live. |
| **3. Analyze** | Why B-tree helps `WHERE gpa >= 8.0` but not unfiltered vector scans. | What happens when two candidates tie to 4 decimal places? | Why `BUG-02` happened when both free-text and `job_id` were sent. | Why `test_ac05` needed `top_k=100` instead of `top_k=50` on `100` rows. |
| **4. Decision** | Why `BLOB` float32 vectors vs JSON text arrays (4× smaller, zero-copy NumPy). | Why `TopKMinHeap` $O(N \log K)$ over full sort $O(N \log N)$ or SQL `ORDER BY`. | Why FastAPI + static Ambrel UI over heavy SPA build steps (clean serverless deploy). | Why 20 fixed concept queries + `ORDER BY RANDOM()` prove `T2-01` & `T2-02`. |
