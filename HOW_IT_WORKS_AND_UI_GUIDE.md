# TalentMesh (`Candidate Semantic Matching System`) — Complete Working & Button-by-Button Guide

> **Course:** `24EBCP302` Mini Project (Theme 2 — Search and Ranking System)  
> **Live App URL:** `http://127.0.0.1:8000`  
> **Start Command:** `python -m uvicorn src.engine3_web.app:app --host 127.0.0.1 --port 8000`

---

## 1. End-to-End Architecture Summary (How Data Flows)
1. **Engine 3 (`src/engine3_web/app.py` + `static/`):** Serves the Ambrel-themed UI and FastAPI REST endpoints (`/api/*`), validates HTTP inputs (`400` / `404` / `409`), and renders results.
2. **Engine 2 (`src/engine2_logic/`):**
   - `Embedder` (`embedder.py`) converts text into L2-normalized **128-d `float32` vectors** (32 semantic concept axes + hashed subword features) loaded once at startup (`NFR-01`).
   - `CosineScorer` (`scorer.py`) computes dot-product cosine similarity in memory (`score_4dp = round(sim, 4)` for ties; `similarity_pct = round(sim * 100, 1)` for display).
   - `TopKMinHeap` (`topk_heap.py`) is a hand-built binary min-heap selecting the top $K$ candidates in $O(N \log K)$ using deterministic tie-breaking: **`score_4dp` ↓ → `gpa` ↓ → `graduation_year` ↑ → `candidate_id` ↑**.
   - `CandidateRanker` (`ranker.py`) orchestrates `min_gpa` filtering, scoring, `TopKMinHeap`, `SQL LIKE` baseline comparison, and `search_log` recording.
3. **Engine 1 (`src/engine1_db/`):**
   - `DatabaseManager` (`db_manager.py`) manages SQLite 3NF tables (`candidate`, `job_posting`, `benchmark_run`, `search_log`) with `CHECK` constraints (`gpa BETWEEN 0.0 AND 10.0`, non-empty strings), parameterized SQL, and toggleable B-tree indexes (`idx_candidate_gpa`, `idx_candidate_grad_year`).
4. **Engine 4 (`src/engine4_tests/`):**
   - `test_suite.py` (`AC-01`–`AC-12` + 20-query recall), `paper_trace_verify.py` (3-record manual trace), and `benchmark_runner.py` (100 vs. 10,000 × Unindexed/Indexed matrix).

---

## 2. Every Top-Bar & Navigation Control

| Control | Location | What Happens When Clicked |
| :--- | :--- | :--- |
| **`TalentMesh` Logo** | Top-left navbar | Calls `switchView('home')`, returning to Overview. |
| **`OVERVIEW` / `SEARCH LAB` / `CANDIDATES` / `JOB ROLES` / `BENCHMARKS` / `ARCHITECTURE`** | Top navbar & Dashboard left rail | Calls `switchView(viewName)`: hides current section, shows target `<section id="view-...">`, and auto-loads fresh data (`loadCandidatesTable()`, `renderJobsGrid()`, or `loadBenchmarkHistory()`). |
| **`Light` / `Dark` Pill Toggle** | Top-right navbar (and Settings) | Calls `applyTheme('light' \| 'dark')`: sets `data-theme` on `<html>`, persists choice to `localStorage` (`talentmesh_theme`), and switches CSS custom properties + canvas fibre colors. |
| **`GET STARTED`** | Top-right navbar | Smooth-scrolls directly to `#dashboardCard` on Overview. |

---

## 3. Overview Tab (`#view-home`) — Every Button & Widget

| Element | Action / Endpoint | Internal Working |
| :--- | :--- | :--- |
| **`START MATCHING +`** | Hero primary CTA | Smooth-scrolls to `#dashboardCard`. |
| **`RUN BENCHMARK`** | Hero secondary CTA → `POST /api/benchmark/run` | Switches to **Benchmarks** tab and executes the 4-matrix `100` vs `10,000` benchmark. |
| **Search Input (`#homeQueryInput`)** | `input` event + form submit | Typing resets `#homeJobSelect` to `"Any Job Role"` so free-text and job-role modes never clash. |
| **Job Role Dropdown (`#homeJobSelect`)** | `change` event → `POST /api/search` | Clears `#homeQueryInput` and immediately runs semantic matching against that job's stored embedding (`job_id`). |
| **Min. GPA Dropdown (`#homeMinGpaSelect`)** | Used on search submit | Passes `min_gpa` (`0` to `9.0`) to Engine 1 (`WHERE gpa >= ?`) before in-memory scoring. |
| **`Match Candidates →`** | `submit` → `POST /api/search` | Sends `{ query, job_id, min_gpa, top_k: 10, compare_like: true }`, updates Top 3 cards, KPIs, and insight banner. |
| **`Open Search Lab →`** | Click | Copies current query & `min_gpa` into Search Lab, switches view, and runs full comparison. |
| **Candidate Row (e.g., `Aarav Sharma`)** | Click | Opens the **Slide-Over Candidate Inspector Drawer** (`#candidateDrawer`) showing cosine %, `score_4dp`, raw DB row position, tie-break keys, matched concepts, summary, and an **Edit Candidate Profile** button. |
| **`Run Benchmark`** (Benchmark Output box) | Click → `POST /api/benchmark/run` | Runs the 4-matrix benchmark (`100` & `10,000` × Unindexed/Indexed) and logs results to `benchmark_run`. |
| **4 Preset Tiles (`Preset 01`–`04`)** | Click → `POST /api/search` | Fills `#homeQueryInput` with the preset concept (`Backend JavaScript`, `Data Science Predictive Modeling`, etc.) and immediately runs search. |

---

## 4. Search Lab Tab (`#view-search`) — Every Button & Toggle

| Element | Action / Endpoint | Internal Working |
| :--- | :--- | :--- |
| **Concept Query Box (`#labQueryInput`)** | `input` / `submit` | Clears `#labJobSelect` when typing; blank query with no job selected returns `HTTP 400` in `#labErrorBanner`. |
| **Job Role Dropdown (`#labJobSelect`)** | `change` → `POST /api/search` | Clears `#labQueryInput`, auto-populates the job's `min_gpa` if currently `0`, and immediately runs semantic search for that `job_id`. |
| **Min GPA (`#labMinGpa`) & Top K (`#labTopK`)** | Submitted with `Run Search →` | Filters candidates (`gpa >= min_gpa`) and sets `TopKMinHeap(k)` size (`5`, `10`, `20`, `50`). |
| **`Randomize SQL Row Order (ORDER BY RANDOM())`** | Checkbox → `randomize_db_order: true` | Forces SQLite to return rows in random order (`T2-02` / `AC-12`). Proves **1. Semantic + Tie-Break Rank** stays identical while **DB Order** (`db_row_position`) scrambles. |
| **`SQL LIKE` / `DB Order` Segmented Tabs** | Click | Switches the right comparison panel between `like_baseline` (exact SQL `LIKE '%query%'`) and `db_insertion_order_comparison` (raw DB arrival order vs. app rank). |

---

## 5. Candidates, Job Roles, Benchmarks, Architecture & Settings

- **Candidates Tab (`#view-candidates`):**
  - **`Seed 100` / `Seed 10,000`** → `POST /api/datasets/seed`: Atomically replaces `candidate` table with 100 or 10,000 synthetic pre-embedded profiles and applies B-tree indexes.
  - **`+ Add Candidate`** → Opens modal; **`Save & Generate Vector`** calls `POST /api/candidates` (or `PUT /api/candidates/{id}` on **Edit**). Rejects `GPA < 0` or `> 10`, blank name, or duplicate ID with `HTTP 400`/`409` inline error (`AC-06`).
  - **`Test`** (per row & in Drawer) → Jumps to Search Lab and runs semantic search against that candidate's skills so you can immediately verify their live ranking.
  - **`Delete`** (per row & in Drawer) → Calls `DELETE /api/candidates/{id}`, removes the record in real time, and refreshes Overview counts and Search results.
  - **Filter Input (`#candFilterInput`)**: Live client-side filter over visible rows by name, skill, or branch.
- **Job Roles Tab (`#view-jobs`):**
  - **`+ Add Job Posting`** → `POST /api/jobs`: Validates title/skills/min_gpa, encodes job text into a 128-d vector, and stores in `job_posting`.
  - **`Find Best Matches →`** on any job card: Switches to Search Lab, pre-selects that `job_id` + `min_gpa`, and runs semantic search.
  - **`Delete`** on any job card → Calls `DELETE /api/jobs/{id}` and refreshes the job grid and Overview KPIs.
- **Benchmarks Tab (`#view-benchmarks`):**
  - **`Run 4-Matrix Benchmark`** → `POST /api/benchmark/run`: Tests `100` & `10,000` rows with indexes dropped vs. applied, verifying `< 3,000 ms` (`NFR-01`) and printing the `T2-03` index analysis.
- **Architecture Tab (`#view-about`):**
  - Displays Figure 1 (**Four-Engine Layered Architecture** SVG), Figure 2 (**Level-1 Data Flow** SVG), all 4 teammate ownership cards (Manikanta, Yash, Samarth, Dhruv with GitHub/LinkedIn links), and **Integration Map v2**.
- **Settings Tab (`#view-settings`):**
  - **`Light Theme` / `Dark Theme`**: Switches color theme and persists in `localStorage`.
  - **`100 Candidates (Indexed)` / `10,000 (Indexed)` / `10,000 (No Indexes)`** → `POST /api/datasets/seed`: Lets you switch dataset scale and index state in one click.
