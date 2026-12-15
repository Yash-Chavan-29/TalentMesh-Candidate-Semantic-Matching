# TalentMesh — Candidate Semantic Matching System

> **24EBCP302 Mini Project · Theme 2: Search and Ranking System**  
> **Department of Computer Applications (BCA), KLE Technological University, Hubballi**  
> **Live App:** https://talentmesh-candidate-semantic-match.vercel.app  
> *"Why does this result come first — did you decide that, or did the database?"*

**TalentMesh** replaces brittle exact-keyword `SQL LIKE` queries and arbitrary database row ordering with **128-d semantic vector embeddings**, **in-memory cosine similarity scoring**, **deterministic 4-key tie-breaking** via a hand-built `TopKMinHeap`, and **100 vs. 10,000-row performance benchmarking** (`13/13 PyTests Passing`).

---

## Screenshots

| Dark Theme (Ambrel Obsidian & Gold) | Warm Light Theme & Search Lab | Architecture & Settings |
| :---: | :---: | :---: |
| ![Overview & Search](./docs/screenshots/01_overview_and_search.png) | ![Light Mode Search Lab](./docs/screenshots/02_light_mode_search_lab.png) | ![Architecture & Settings](./docs/screenshots/03_architecture_and_settings.png) |

---

## Four-Engine Architecture & Team Ownership

| Engine | Core Subject | Owner | USN | Key Modules |
| :--- | :--- | :--- | :--- | :--- |
| **Engine 1: Data & Integrity** | DBMS | **K. Manikanta Acchi Reddy** | `01FE24BCA035` | `schema.sql`, `indexes.sql`, `db_manager.py`, `synthetic_generator.py` |
| **Engine 2: Logic & Rule** | DS & Programming | **Yash P Chavan** *(Team Lead)* | `01FE24BCA030` | `embedder.py`, `scorer.py`, `topk_heap.py`, `ranker.py`, `models.py` |
| **Engine 3: Interface & Access** | Web Technologies | **Samarth Mohan Dandin** | `01FE24BCA054` | `app.py`, `static/index.html`, `styles.css`, `app.js` |
| **Engine 4: Testing & Validation** | SE & SDLC | **Dhruv Vernekar** | `01FE24BCA050` | `test_suite.py`, `paper_trace_verify.py`, `benchmark_runner.py`, `test_queries_20.json` |

---

## Key Features
- **Concept Over Keyword (`T2-01`, `AC-01`):** Searching `"Backend JavaScript"` ranks `"Node.js, Express, REST API"` candidates at the top while the side-by-side `SQL LIKE` baseline returns `0` rows.
- **Deterministic Tie-Breaking (`T2-02`, `AC-03`, `AC-12`):** Hand-built `TopKMinHeap` ranks by `round(score, 4)` ↓ → `gpa` ↓ → `graduation_year` ↑ → `candidate_id` ↑ in application memory—100% invariant even under `ORDER BY RANDOM()`.
- **100 vs. 10,000 Benchmarks (`T2-03`, `FR-12`, `NFR-01`):** Measures `db_fetch_ms`, `scoring_ms`, `ranking_ms`, and `total_ms` with and without B-tree indexes (`~110 ms` total on 10,000 records, well under the `3,000 ms` budget).
- **Dual-Theme Ambrel UI:** Dark Obsidian & Gold (`#0E0904` / `#E7BD64`) and Warm Linen & Espresso-Gold (`#EFEAE0` / `#B07B2C`) with live SVG Architecture & Data Flow diagrams, Candidate Inspector drawer, and Job Role matching.

---

## Quick Start (Local)

```bash
pip install -r requirements.txt
python -m uvicorn src.engine3_web.app:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`.

### Run Automated Verification
```bash
python -m src.engine4_tests.paper_trace_verify
pytest src/engine4_tests/test_suite.py -v
```
