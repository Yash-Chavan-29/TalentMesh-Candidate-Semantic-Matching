# Gate 2, Gate 3 & Gate 4 Self-Assessment Checklist (`You: Y / P / N`)

> Fill the `You` and `Where It Is` columns before each review; your mentor completes `Mentor` and `Marks` during the review.

## Gate 2 / Review 3 — Technical Design & Interfaces (10 ISA Marks)
| # | What You Must Bring | CO | You | Where It Is | Mentor | Marks |
| :--- | :--- | :--- | :---: | :--- | :--- | :---: |
| A1 | 4-Engine modular architecture diagram & OOP responsibilities | CO3 | Y | `ARCHITECTURE.md §1`, `03_Gate2_Design_Architecture/Gate2_Design_and_Interfaces.md`, UI Architecture tab (Fig 1) | | / 2 |
| A2 | Normalized ER diagram (PK/CHECK) & Engine interface contracts (incl. empty/error) | CO3 | Y | `ARCHITECTURE.md §2–3`, `src/engine1_db/schema.sql` | | / 2 |
| A3 | Numbered logic, hand-built DS rationale (`TopKMinHeap`) & Theme 2 tie-break/score rules | CO3 | Y | `ARCHITECTURE.md §4`, `src/engine2_logic/topk_heap.py`, `scorer.py` | | / 3 |
| A4 | Level-1 DFD, Integration Map v2 (exact filenames) & RTM v2 | CO3 | Y | `ARCHITECTURE.md §5–6`, UI Architecture tab (Fig 2 & Integration Map v2) | | / 3 |

## Gate 3 / Review 4 — Engine Readiness, Build & Testing (15 ISA Marks)
| # | What You Must Bring | CO | You | Where It Is | Mentor | Marks |
| :--- | :--- | :--- | :---: | :--- | :--- | :---: |
| A1 | Working E1–E3, hand-built DS, and 3-record paper trace (`100%` match) | CO4 | Y | `src/engine1_db`..`engine3_web`, `src/engine4_tests/paper_trace_verify.py` | | / 4 |
| A2 | End-to-end integration + Direct-DB (`CHECK`) & API (`HTTP 400`) refusal + `ORDER BY RANDOM()` proof | CO4 | Y | `04_Gate3_Build_and_Engine_Testing/Gate3_Build_Traces_and_Tests.md`, `test_suite.py` | | / 4 |
| A3 | Boundary/failure test table (`AC-01`–`AC-12`), 20-query suite & 100/10k KPI dry-run | CO4 | Y | `src/engine4_tests/test_suite.py`, `test_queries_20.json`, `benchmark_runner.py` | | / 4 |
| A4 | Git commit log, updated `AI_Usage_Log.md` & live code defense | CO4 | Y | `00_Admin_and_Logs/AI_Usage_Log.md`, GitHub commit history | | / 3 |

## Gate 4 / Review 5 — System Validation, KPI Closure & Report (10 ISA Marks)
| # | What You Must Bring | CO | You | Where It Is | Mentor | Marks |
| :--- | :--- | :--- | :---: | :--- | :--- | :---: |
| A1 | Full 4-engine working system across views & edge screens (`NO_MATCHES_AFTER_FILTER`, `SQL LIKE 0 rows`) | CO5 | Y | Live app (`https://talentmesh-candidate-semantic-match.vercel.app`), `HOW_IT_WORKS_AND_UI_GUIDE.md` | | / 3 |
| A2 | System/E2E tests & regression retest proof (`13/13` passing) | CO5 | Y | `05_Gate4_Validation_and_Report/Gate4_Validation_RCA_and_Final_Report.md` | | / 2 |
| A3 | Final Theme 2 KPIs & Defect Log with Root Cause Analysis (RCA) | CO5 | Y | `05_Gate4_Validation_and_Report/Gate4_Validation_RCA_and_Final_Report.md §5–6` | | / 3 |
| A4 | Final Technical Report + 4-level individual viva prep | CO5 | Y | `05_Gate4_Validation_and_Report/Gate4_Validation_RCA_and_Final_Report.md` | | / 2 |
