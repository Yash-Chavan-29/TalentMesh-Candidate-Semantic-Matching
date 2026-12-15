# Gate 3 / Review 4 — Build, Paper Trace, Bypass Proofs & Engine Tests (`04_Gate3_Build_and_Engine_Testing`)

> **Project:** Candidate Semantic Matching System (`TalentMesh`) · **Theme 2**

---

## A1. 3-Record Paper Trace vs. Live Engine 2 Output (`paper_trace_verify.py`)
Query: **`"Backend JavaScript"`** (`128-d` L2-normalized vectors, `round(sim, 4)` tie rule):

| Record | Skills & GPA | Paper-Trace Expected | Live Engine 2 Output | Match |
| :--- | :--- | :--- | :--- | :---: |
| `ID=102` (`Trace-Beta`) | `Node.js, Express, REST API` · GPA `9.1` | Rank #1 (`90.8%`, `0.9078`) — ties `101` on score, wins on GPA `9.1 > 8.4` | Rank #1 (`90.8%`, `0.9078`) | **PASS** |
| `ID=101` (`Trace-Alpha`) | `Node.js, Express, REST API` · GPA `8.4` | Rank #2 (`90.8%`, `0.9078`) | Rank #2 (`90.8%`, `0.9078`) | **PASS** |
| `ID=103` (`Trace-Gamma`) | `Figma, UI/UX, Wireframing` · GPA `9.6` | Rank #3 (`0.0%`, `0.0`) — low concept match despite highest GPA | Rank #3 (`0.0%`, `0.0`) | **PASS** |

---

## A2. Direct-DB Bypass, API Validation & DB-Order Independence Proofs
1. **Direct-DB Bypass Refusal (Engine 1 — `test_ac06`):**
   - Executed raw SQL `INSERT INTO candidate (..., gpa, ...) VALUES (9999, ..., 12.5, ...)` bypassing API & Engine 2.
   - **Result:** Refused by SQLite `CHECK (gpa >= 0.0 AND gpa <= 10.0)` with `sqlite3.IntegrityError`.
2. **Server-Side API Refusal (Engine 3 — `test_ac06`, `test_ac10`):**
   - `POST /api/candidates` with `gpa: 11.0`, `gpa: -1.0`, blank `name`, or duplicate `candidate_id: 1` returns `HTTP 400` / `409` with `{ "error": "..." }` and zero partial saves.
   - `POST /api/search` with `{ "query": "   " }` returns `HTTP 400`.
3. **Database Row-Order Independence (`T2-02`, `AC-12`):**
   - Toggled `randomize_db_order=True` (`SELECT ... ORDER BY RANDOM()`) across 5 runs; ranked `candidate_id` output remained **100% identical** to default fetch order.

---

## A3. Automated Test Table (`pytest src/engine4_tests/test_suite.py -v` — 14/14 Passing)

| Test ID | Verifies | Scenario | Expected | Actual | Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `paper_trace` | Gate 3 A1 | 3-record manual cosine & tie-break | Exact 100% match | `102 -> 101 -> 103` (`90.8%`, `0.9078`) | **PASS** |
| `AC-01` | `FR-04,05,T2-01` | `"Backend JavaScript"` vs `"Node.js, Express"` | Top 10 semantic; `LIKE` = 0 | Candidate #4 in top 10; `LIKE` = 0 | **PASS** |
| `AC-02` | `FR-06,09` | Higher vs lower relevance | Ranked desc, 1 decimal `%` | Passed | **PASS** |
| `AC-03` | `FR-07,T2-02` | Equal score tie-break (reverse insert) | GPA ↓, year ↑, ID ↑ | `[3, 8, 5, 10]` | **PASS** |
| `AC-04` | `FR-07,NFR-04` | 20 identical search runs | Identical ordered IDs | 20/20 identical | **PASS** |
| `AC-05` | `FR-08` | `min_gpa >= 8.0` vs unfiltered (`top_k=100`) | Exact relative subset | Exact match | **PASS** |
| `AC-06` | `FR-03` | Invalid GPA, blank name, dup ID, empty query | Rejected, 0 partial saves | `400`/`409` + DB `IntegrityError` | **PASS** |
| `AC-07` | `FR-01,02,04` | Add new candidate & job | 128-d vector stored & searchable | Immediately matched | **PASS** |
| `AC-08,09` | `FR-11,12,NFR-01` | 100 & 10k synthetic + 4-matrix benchmark | 4 runs stored, `< 3000 ms` | All `< 3000 ms` (`~110 ms` at 10k) | **PASS** |
| `AC-10,11` | `FR-10,13` | REST `/api/search` + LIKE comparison | `200` valid, `400` invalid | Passed | **PASS** |
| `AC-12` | `T2-02` | `ORDER BY RANDOM()` vs normal | Identical ranked output | 5/5 identical | **PASS** |
| `20-Query` | Theme 2 KPI | 20 fixed queries (`test_queries_20.json`) | `>= 80%` (`16/20`) in top 5 | `>= 16/20` passed | **PASS** |
| `UI Smoke` | `Engine 3` | `/`, `/static/styles.css`, `/static/app.js`, `/api/overview` | `HTTP 200` | Passed | **PASS** |
| `Real-Time CRUD` | `FR-01,02,13` | `DELETE /api/candidates/{id}` & `DELETE /api/jobs/{id}` | `200` then `404` | Passed | **PASS** |
