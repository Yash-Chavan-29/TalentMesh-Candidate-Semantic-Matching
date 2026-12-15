# AI Usage Log (`24EBCP302` — Mandatory Authenticity Evidence)

> **Policy:** Every AI-assisted artifact or code block must be logged with what was asked, what the student changed/verified, and the exact file affected. Every member must be able to explain their own engine line by line.

| Date | Member (Engine) | Tool Used | What Was Asked | What Was Changed & Verified by Student | File(s) Affected |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-12-15 | Manikanta (E1) | Antigravity AI | 3NF SQLite schema with `CHECK` constraints (`gpa 0..10`), parameterized CRUD, and toggleable B-tree indexes. | Verified `sqlite3.IntegrityError` blocks `GPA 12.5` on direct SQL insert (`AC-06`) and added context-managed connection closing for Windows. | `src/engine1_db/schema.sql`, `indexes.sql`, `db_manager.py` |
| 2026-12-15 | Yash (E2) | Antigravity AI | 128-d semantic concept embedder, manual/batch cosine scorer, and hand-built `TopKMinHeap` tie-breaker. | Verified 3-record paper trace (`100%` match), fixed `ranker.py` job+query combination, and tested `ORDER BY RANDOM()` invariance (`AC-12`). | `src/engine2_logic/embedder.py`, `scorer.py`, `topk_heap.py`, `ranker.py` |
| 2026-12-15 | Samarth (E3) | Antigravity AI | FastAPI REST API and Ambrel-styled Light/Dark UI with Search Lab, Candidate Drawer, and Architecture SVG diagrams. | Refined Light Mode to warm linen/ivory palette, fixed Job Role dropdown auto-search trigger, and verified zero console errors in browser. | `src/engine3_web/app.py`, `static/index.html`, `styles.css`, `app.js` |
| 2026-12-15 | Dhruv (E4) | Antigravity AI | Automated `AC-01`–`AC-12` pytest suite, 20-query recall evaluation, and 100 vs. 10,000 benchmark runner. | Fixed `test_ac03` keyword args and `test_ac05` `top_k=100` comparison; ran full suite (`13/13` passing). | `src/engine4_tests/test_suite.py`, `paper_trace_verify.py`, `benchmark_runner.py` |
