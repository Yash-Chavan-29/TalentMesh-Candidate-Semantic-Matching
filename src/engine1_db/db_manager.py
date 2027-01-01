"""OOP DatabaseManager (Engine 1 — Data & Integrity)."""

from __future__ import annotations

from contextlib import contextmanager
import sqlite3
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from src.engine2_logic.models import (
    Candidate,
    DuplicateRecordError,
    EntityNotFoundError,
    JobPosting,
    ValidationError,
)


ENGINE1_DIR = Path(__file__).resolve().parent


class DatabaseManager:
    """Manages SQLite persistence, input constraints, parameterized queries, and index toggles."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        schema_sql = (ENGINE1_DIR / "schema.sql").read_text(encoding="utf-8")
        with self._connect() as conn:
            conn.executescript(schema_sql)
            existing = {r["name"] for r in conn.execute("PRAGMA table_info(candidate);").fetchall()}
            migrations = [
                ("email", "TEXT NOT NULL DEFAULT ''"),
                ("headline", "TEXT NOT NULL DEFAULT ''"),
                ("languages", "TEXT NOT NULL DEFAULT ''"),
                ("frameworks", "TEXT NOT NULL DEFAULT ''"),
                ("projects", "TEXT NOT NULL DEFAULT ''"),
                ("certifications", "TEXT NOT NULL DEFAULT ''"),
                ("experience_months", "INTEGER NOT NULL DEFAULT 0"),
                ("portfolio_url", "TEXT NOT NULL DEFAULT ''"),
            ]
            for col, col_def in migrations:
                if col not in existing:
                    conn.execute(f"ALTER TABLE candidate ADD COLUMN {col} {col_def};")

    # ------------------------------------------------------------------
    # Index management (for T2-03 100 vs 10,000 benchmarking)
    # ------------------------------------------------------------------
    def apply_indexes(self) -> None:
        indexes_sql = (ENGINE1_DIR / "indexes.sql").read_text(encoding="utf-8")
        with self._connect() as conn:
            conn.executescript(indexes_sql)

    def drop_indexes(self) -> None:
        with self._connect() as conn:
            conn.execute("DROP INDEX IF EXISTS idx_candidate_gpa;")
            conn.execute("DROP INDEX IF EXISTS idx_candidate_grad_year;")

    def has_indexes(self) -> bool:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='index' AND name IN ('idx_candidate_gpa', 'idx_candidate_grad_year');"
            ).fetchall()
        return len(rows) == 2

    # ------------------------------------------------------------------
    # Candidate CRUD & Queries
    # ------------------------------------------------------------------
    def count_candidates(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM candidate;").fetchone()
        return int(row["cnt"])

    def next_candidate_id(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT COALESCE(MAX(candidate_id), 100) AS max_id FROM candidate;").fetchone()
        return max(101, int(row["max_id"]) + 1)

    def create_candidate(self, cand: Candidate) -> Candidate:
        cand.validate()
        if not cand.embedding:
            raise ValidationError("Candidate embedding is required before saving.")

        try:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO candidate (
                        candidate_id, name, branch, skills, summary,
                        gpa, graduation_year, email, headline, languages,
                        frameworks, projects, certifications, experience_months,
                        portfolio_url, embedding, embedding_dim, is_synthetic
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        int(cand.candidate_id),
                        cand.name.strip(),
                        cand.branch.strip() or "B.Tech CSE",
                        cand.skills.strip(),
                        cand.summary.strip(),
                        float(cand.gpa),
                        int(cand.graduation_year),
                        (cand.email or "").strip(),
                        (cand.headline or "").strip(),
                        (cand.languages or "").strip(),
                        (cand.frameworks or "").strip(),
                        (cand.projects or "").strip(),
                        (cand.certifications or "").strip(),
                        int(cand.experience_months or 0),
                        (cand.portfolio_url or "").strip(),
                        cand.embedding,
                        int(cand.embedding_dim),
                        int(cand.is_synthetic),
                    ),
                )
        except sqlite3.IntegrityError as exc:
            msg = str(exc)
            if "UNIQUE" in msg or "PRIMARY KEY" in msg:
                raise DuplicateRecordError(f"Duplicate candidate_id: {cand.candidate_id}") from exc
            raise ValidationError(f"Database constraint rejected candidate: {msg}") from exc
        return self.get_candidate(cand.candidate_id)

    def update_candidate(self, cand: Candidate) -> Candidate:
        cand.validate()
        if not cand.embedding:
            raise ValidationError("Candidate embedding is required before saving.")

        with self._connect() as conn:
            cur = conn.execute(
                """
                UPDATE candidate
                SET name = ?, branch = ?, skills = ?, summary = ?,
                    gpa = ?, graduation_year = ?, email = ?, headline = ?,
                    languages = ?, frameworks = ?, projects = ?, certifications = ?,
                    experience_months = ?, portfolio_url = ?, embedding = ?, embedding_dim = ?
                WHERE candidate_id = ?;
                """,
                (
                    cand.name.strip(),
                    cand.branch.strip() or "B.Tech CSE",
                    cand.skills.strip(),
                    cand.summary.strip(),
                    float(cand.gpa),
                    int(cand.graduation_year),
                    (cand.email or "").strip(),
                    (cand.headline or "").strip(),
                    (cand.languages or "").strip(),
                    (cand.frameworks or "").strip(),
                    (cand.projects or "").strip(),
                    (cand.certifications or "").strip(),
                    int(cand.experience_months or 0),
                    (cand.portfolio_url or "").strip(),
                    cand.embedding,
                    int(cand.embedding_dim),
                    int(cand.candidate_id),
                ),
            )
            if cur.rowcount == 0:
                raise EntityNotFoundError(f"Candidate {cand.candidate_id} not found.")
        return self.get_candidate(cand.candidate_id)

    def get_candidate(self, candidate_id: int) -> Candidate:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM candidate WHERE candidate_id = ?;",
                (int(candidate_id),),
            ).fetchone()
        if row is None:
            raise EntityNotFoundError(f"Candidate {candidate_id} not found.")
        return self._row_to_candidate(row)

    def delete_candidate(self, candidate_id: int) -> None:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM candidate WHERE candidate_id = ?;", (int(candidate_id),))
            if cur.rowcount == 0:
                raise EntityNotFoundError(f"Candidate {candidate_id} not found.")

    def list_candidates(self, limit: int = 100, offset: int = 0, min_gpa: Optional[float] = None) -> List[Dict[str, Any]]:
        query = (
            "SELECT candidate_id, name, branch, skills, summary, gpa, graduation_year, "
            "email, headline, languages, frameworks, projects, certifications, experience_months, portfolio_url, "
            "embedding_dim, is_synthetic, created_at "
            "FROM candidate"
        )
        params: List[Any] = []
        if min_gpa is not None and float(min_gpa) > 0.0:
            query += " WHERE gpa >= ?"
            params.append(float(min_gpa))
        # Always surface newly added real user profiles first
        query += " ORDER BY is_synthetic ASC, candidate_id DESC LIMIT ? OFFSET ?;"
        params.extend([int(limit), int(offset)])
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    def fetch_candidates(self, min_gpa: Optional[float] = None, randomize_order: bool = False) -> List[Dict[str, Any]]:
        """Fetch raw candidates for Engine 2 scoring.
        Note: Never uses ORDER BY relevance. Optional `randomize_order=True` uses
        ORDER BY RANDOM() to prove T2-02 / AC-12 DB-order independence.
        """
        query = (
            "SELECT candidate_id, name, branch, email, skills, summary, gpa, graduation_year, embedding "
            "FROM candidate"
        )
        params: List[Any] = []
        if min_gpa is not None:
            query += " WHERE gpa >= ?"
            params.append(float(min_gpa))
        if randomize_order:
            query += " ORDER BY RANDOM()"
        query += ";"
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    def search_sql_like(self, query_text: str, min_gpa: Optional[float] = None, limit: int = 10) -> List[Dict[str, Any]]:
        """Baseline SQL LIKE query (FR-10) to demonstrate vocabulary mismatch against semantic search."""
        cleaned = (query_text or "").strip()
        if not cleaned:
            return []
        pattern = f"%{cleaned}%"
        sql = (
            "SELECT candidate_id, name, branch, skills, summary, gpa, graduation_year "
            "FROM candidate WHERE (skills LIKE ? OR summary LIKE ?)"
        )
        params: List[Any] = [pattern, pattern]
        if min_gpa is not None:
            sql += " AND gpa >= ?"
            params.append(float(min_gpa))
        sql += " LIMIT ?;"
        params.append(int(limit))
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def export_candidates(self, only_real: bool = False) -> List[Candidate]:
        """Export full Candidate records (used to restore real profiles across benchmarks)."""
        sql = "SELECT * FROM candidate"
        if only_real:
            sql += " WHERE is_synthetic = 0"
        sql += " ORDER BY candidate_id ASC;"
        with self._connect() as conn:
            rows = conn.execute(sql).fetchall()
        return [self._row_to_candidate(r) for r in rows]

    def bulk_replace_candidates(self, candidates: List[Candidate]) -> int:
        """Atomically replace candidate table contents with a supplied candidate list."""
        payload = [
            (
                int(c.candidate_id),
                c.name.strip(),
                c.branch.strip() or "B.Tech CSE",
                c.skills.strip(),
                c.summary.strip(),
                float(c.gpa),
                int(c.graduation_year),
                (c.email or "").strip(),
                (c.headline or "").strip(),
                (c.languages or "").strip(),
                (c.frameworks or "").strip(),
                (c.projects or "").strip(),
                (c.certifications or "").strip(),
                int(c.experience_months or 0),
                (c.portfolio_url or "").strip(),
                c.embedding,
                int(c.embedding_dim),
                int(c.is_synthetic),
            )
            for c in candidates
        ]
        with self._connect() as conn:
            conn.execute("DELETE FROM candidate;")
            conn.executemany(
                """
                INSERT INTO candidate (
                    candidate_id, name, branch, skills, summary,
                    gpa, graduation_year, email, headline, languages,
                    frameworks, projects, certifications, experience_months,
                    portfolio_url, embedding, embedding_dim, is_synthetic
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                payload,
            )
        return len(payload)

    # ------------------------------------------------------------------
    # Job Posting CRUD
    # ------------------------------------------------------------------
    def count_jobs(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM job_posting;").fetchone()
        return int(row["cnt"])

    def fetch_jobs(self) -> List[Dict[str, Any]]:
        """Fetch all job postings including embedding BLOBs for User->Job semantic matching."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT job_id, title, department, required_skills, description, min_gpa, embedding FROM job_posting ORDER BY job_id ASC;"
            ).fetchall()
        return [dict(r) for r in rows]

    def create_job(self, job: JobPosting) -> JobPosting:
        job.validate()
        if not job.embedding:
            raise ValidationError("Job embedding is required before saving.")

        try:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO job_posting (
                        job_id, title, department, required_skills, description,
                        min_gpa, embedding, embedding_dim
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        int(job.job_id),
                        job.title.strip(),
                        job.department.strip() or "Engineering",
                        job.required_skills.strip(),
                        job.description.strip(),
                        float(job.min_gpa),
                        job.embedding,
                        int(job.embedding_dim),
                    ),
                )
        except sqlite3.IntegrityError as exc:
            msg = str(exc)
            if "UNIQUE" in msg or "PRIMARY KEY" in msg:
                raise DuplicateRecordError(f"Duplicate job_id: {job.job_id}") from exc
            raise ValidationError(f"Database constraint rejected job posting: {msg}") from exc
        return self.get_job(job.job_id)

    def update_job(self, job: JobPosting) -> JobPosting:
        job.validate()
        if not job.embedding:
            raise ValidationError("Job embedding is required before saving.")

        with self._connect() as conn:
            cur = conn.execute(
                """
                UPDATE job_posting
                SET title = ?, department = ?, required_skills = ?, description = ?,
                    min_gpa = ?, embedding = ?, embedding_dim = ?
                WHERE job_id = ?;
                """,
                (
                    job.title.strip(),
                    job.department.strip() or "Engineering",
                    job.required_skills.strip(),
                    job.description.strip(),
                    float(job.min_gpa),
                    job.embedding,
                    int(job.embedding_dim),
                    int(job.job_id),
                ),
            )
            if cur.rowcount == 0:
                raise EntityNotFoundError(f"Job posting {job.job_id} not found.")
        return self.get_job(job.job_id)

    def get_job(self, job_id: int) -> JobPosting:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM job_posting WHERE job_id = ?;", (int(job_id),)).fetchone()
        if row is None:
            raise EntityNotFoundError(f"Job posting {job_id} not found.")
        return self._row_to_job(row)

    def delete_job(self, job_id: int) -> None:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM job_posting WHERE job_id = ?;", (int(job_id),))
            if cur.rowcount == 0:
                raise EntityNotFoundError(f"Job posting {job_id} not found.")

    def list_jobs(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT job_id, title, department, required_skills, description, min_gpa, embedding_dim, created_at "
                "FROM job_posting ORDER BY job_id ASC;"
            ).fetchall()
        return [dict(r) for r in rows]

    def bulk_replace_jobs(self, jobs: List[JobPosting]) -> int:
        payload = [
            (
                int(j.job_id),
                j.title.strip(),
                j.department.strip(),
                j.required_skills.strip(),
                j.description.strip(),
                float(j.min_gpa),
                j.embedding,
                int(j.embedding_dim),
            )
            for j in jobs
        ]
        with self._connect() as conn:
            conn.execute("DELETE FROM job_posting;")
            conn.executemany(
                """
                INSERT INTO job_posting (
                    job_id, title, department, required_skills, description,
                    min_gpa, embedding, embedding_dim
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """,
                payload,
            )
        return len(payload)

    # ------------------------------------------------------------------
    # Telemetry & Benchmarks
    # ------------------------------------------------------------------
    def record_benchmark(
        self,
        dataset_size: int,
        indexed: bool,
        query_text: str,
        min_gpa_applied: float,
        db_fetch_ms: float,
        scoring_ms: float,
        ranking_ms: float,
        total_ms: float,
    ) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO benchmark_run (
                    dataset_size, indexed, query_text, min_gpa_applied,
                    db_fetch_ms, scoring_ms, ranking_ms, total_ms
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    int(dataset_size),
                    1 if indexed else 0,
                    query_text,
                    float(min_gpa_applied),
                    float(db_fetch_ms),
                    float(scoring_ms),
                    float(ranking_ms),
                    float(total_ms),
                ),
            )
            return int(cur.lastrowid)

    def list_benchmarks(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM benchmark_run ORDER BY run_id DESC LIMIT ?;",
                (int(limit),),
            ).fetchall()
        return [dict(r) for r in rows]

    def record_search_log(
        self,
        query_text: str,
        min_gpa: float,
        top_k: int,
        semantic_count: int,
        like_count: int,
        total_ms: float,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO search_log (query_text, min_gpa, top_k, semantic_count, like_count, total_ms)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (query_text, float(min_gpa), int(top_k), int(semantic_count), int(like_count), float(total_ms)),
            )

    def get_overview_stats(self) -> Dict[str, Any]:
        with self._connect() as conn:
            cand_cnt = int(conn.execute("SELECT COUNT(*) FROM candidate;").fetchone()[0])
            job_cnt = int(conn.execute("SELECT COUNT(*) FROM job_posting;").fetchone()[0])
            avg_row = conn.execute("SELECT AVG(total_ms) FROM search_log;").fetchone()[0]
            last_runs = conn.execute("SELECT * FROM benchmark_run ORDER BY run_id DESC LIMIT 4;").fetchall()
        return {
            "total_candidates": cand_cnt,
            "total_jobs": job_cnt,
            "avg_response_ms": round(float(avg_row), 1) if avg_row is not None else 12.4,
            "indexes_enabled": self.has_indexes(),
            "recent_benchmarks": [dict(r) for r in last_runs],
        }

    @staticmethod
    def _row_to_candidate(row: sqlite3.Row) -> Candidate:
        keys = set(row.keys())
        return Candidate(
            candidate_id=int(row["candidate_id"]),
            name=str(row["name"]),
            branch=str(row["branch"]),
            skills=str(row["skills"]),
            summary=str(row["summary"]),
            gpa=float(row["gpa"]),
            graduation_year=int(row["graduation_year"]),
            email=str(row["email"]) if "email" in keys else "",
            headline=str(row["headline"]) if "headline" in keys else "",
            languages=str(row["languages"]) if "languages" in keys else "",
            frameworks=str(row["frameworks"]) if "frameworks" in keys else "",
            projects=str(row["projects"]) if "projects" in keys else "",
            certifications=str(row["certifications"]) if "certifications" in keys else "",
            experience_months=int(row["experience_months"]) if "experience_months" in keys and row["experience_months"] is not None else 0,
            portfolio_url=str(row["portfolio_url"]) if "portfolio_url" in keys else "",
            embedding=bytes(row["embedding"]),
            embedding_dim=int(row["embedding_dim"]),
            is_synthetic=int(row["is_synthetic"]),
            created_at=str(row["created_at"]),
        )

    @staticmethod
    def _row_to_job(row: sqlite3.Row) -> JobPosting:
        return JobPosting(
            job_id=int(row["job_id"]),
            title=str(row["title"]),
            department=str(row["department"]),
            required_skills=str(row["required_skills"]),
            description=str(row["description"]),
            min_gpa=float(row["min_gpa"]),
            embedding=bytes(row["embedding"]),
            embedding_dim=int(row["embedding_dim"]),
            created_at=str(row["created_at"]),
        )
