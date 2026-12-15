"""FastAPI application factory, startup model warm-up (NFR-01), and REST API (FR-13)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from src.engine1_db.db_manager import DatabaseManager
from src.engine1_db.synthetic_generator import generate_candidates, generate_jobs
from src.engine2_logic.embedder import Embedder
from src.engine2_logic.models import Candidate, DomainError, JobPosting, ValidationError
from src.engine2_logic.ranker import CandidateRanker
from src.engine4_tests.benchmark_runner import BenchmarkRunner


WEB_DIR = Path(__file__).resolve().parent
STATIC_DIR = WEB_DIR / "static"
DEFAULT_DB_PATH = (
    Path("/tmp/talentmesh.db")
    if os.environ.get("VERCEL")
    else Path(__file__).resolve().parents[2] / "data" / "talentmesh.db"
)


class SearchPayload(BaseModel):
    query: Optional[str] = None
    job_id: Optional[int] = None
    min_gpa: Optional[float] = 0.0
    top_k: int = 10
    randomize_db_order: bool = False
    compare_like: bool = True


class CandidatePayload(BaseModel):
    candidate_id: int
    name: str
    branch: str = "B.Tech CSE"
    skills: str
    summary: str = ""
    gpa: float
    graduation_year: int


class JobPayload(BaseModel):
    job_id: int
    title: str
    department: str = "Engineering"
    required_skills: str
    description: str = ""
    min_gpa: float = 0.0


class BenchmarkPayload(BaseModel):
    query_text: str = "Backend JavaScript"
    min_gpa: float = 8.0
    sizes: list[int] = [100, 10000]


class SeedPayload(BaseModel):
    count: int = 100
    indexed: bool = True


def create_app(db_path: Optional[str | Path] = None, seed_count: int = 100, auto_seed: bool = True) -> FastAPI:
    app = FastAPI(title="TalentMesh — Candidate Semantic Matching System", version="1.0.0")

    resolved_db = Path(db_path) if db_path else DEFAULT_DB_PATH
    embedder = Embedder()
    db = DatabaseManager(resolved_db)
    ranker = CandidateRanker(db, embedder)
    benchmark_runner = BenchmarkRunner(db, embedder)

    if auto_seed:
        if db.count_candidates() == 0:
            db.bulk_replace_candidates(generate_candidates(seed_count, embedder, seed=42))
            db.apply_indexes()
        if db.count_jobs() == 0:
            db.bulk_replace_jobs(generate_jobs(embedder))

    app.state.embedder = embedder
    app.state.db = db
    app.state.ranker = ranker
    app.state.benchmark_runner = benchmark_runner

    @app.exception_handler(DomainError)
    async def domain_error_handler(_: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"error": str(exc)})

    @app.get("/")
    async def root_page() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/health")
    async def health() -> Dict[str, Any]:
        return {
            "status": "ok",
            "brand": "TalentMesh",
            "embedder_backend": embedder.backend_name,
            "embedding_dim": embedder.dim,
            "candidates": db.count_candidates(),
            "jobs": db.count_jobs(),
        }

    @app.get("/api/overview")
    async def overview() -> Dict[str, Any]:
        stats = db.get_overview_stats()
        stats["embedder_backend"] = embedder.backend_name
        stats["embedding_dim"] = embedder.dim
        return stats

    @app.post("/api/search")
    async def search_candidates(payload: SearchPayload) -> Dict[str, Any]:
        return ranker.search(
            query_text=payload.query,
            job_id=payload.job_id,
            min_gpa=payload.min_gpa if payload.min_gpa is not None else 0.0,
            top_k=payload.top_k,
            randomize_db_order=payload.randomize_db_order,
            compare_like=payload.compare_like,
        )

    @app.get("/api/candidates")
    async def list_candidates(limit: int = 50, offset: int = 0, min_gpa: Optional[float] = None) -> Dict[str, Any]:
        items = db.list_candidates(limit=limit, offset=offset, min_gpa=min_gpa)
        return {"total": db.count_candidates(), "items": items}

    @app.get("/api/candidates/{candidate_id}")
    async def get_candidate(candidate_id: int) -> Dict[str, Any]:
        c = db.get_candidate(candidate_id)
        return {
            "candidate_id": c.candidate_id,
            "name": c.name,
            "branch": c.branch,
            "skills": c.skills,
            "summary": c.summary,
            "gpa": c.gpa,
            "graduation_year": c.graduation_year,
            "embedding_dim": c.embedding_dim,
            "created_at": c.created_at,
        }

    @app.post("/api/candidates", status_code=201)
    async def create_candidate(payload: CandidatePayload) -> Dict[str, Any]:
        temp = Candidate(
            candidate_id=payload.candidate_id,
            name=payload.name,
            branch=payload.branch,
            skills=payload.skills,
            summary=payload.summary,
            gpa=payload.gpa,
            graduation_year=payload.graduation_year,
            embedding_dim=embedder.dim,
            is_synthetic=1,
        )
        temp.validate()
        blob = embedder.encode_to_bytes(temp.to_embedding_text())
        saved = db.create_candidate(
            Candidate(
                candidate_id=temp.candidate_id,
                name=temp.name,
                branch=temp.branch,
                skills=temp.skills,
                summary=temp.summary,
                gpa=temp.gpa,
                graduation_year=temp.graduation_year,
                embedding=blob,
                embedding_dim=embedder.dim,
                is_synthetic=1,
            )
        )
        return {
            "status": "CREATED",
            "candidate_id": saved.candidate_id,
            "name": saved.name,
            "embedding_dim": saved.embedding_dim,
        }

    @app.put("/api/candidates/{candidate_id}")
    async def update_candidate(candidate_id: int, payload: CandidatePayload) -> Dict[str, Any]:
        if candidate_id != payload.candidate_id:
            raise ValidationError("Path candidate_id must match payload candidate_id.")
        temp = Candidate(
            candidate_id=candidate_id,
            name=payload.name,
            branch=payload.branch,
            skills=payload.skills,
            summary=payload.summary,
            gpa=payload.gpa,
            graduation_year=payload.graduation_year,
            embedding_dim=embedder.dim,
            is_synthetic=1,
        )
        temp.validate()
        blob = embedder.encode_to_bytes(temp.to_embedding_text())
        saved = db.update_candidate(
            Candidate(
                candidate_id=temp.candidate_id,
                name=temp.name,
                branch=temp.branch,
                skills=temp.skills,
                summary=temp.summary,
                gpa=temp.gpa,
                graduation_year=temp.graduation_year,
                embedding=blob,
                embedding_dim=embedder.dim,
                is_synthetic=1,
            )
        )
        return {
            "status": "UPDATED",
            "candidate_id": saved.candidate_id,
            "name": saved.name,
            "embedding_dim": saved.embedding_dim,
        }

    @app.delete("/api/candidates/{candidate_id}")
    async def delete_candidate(candidate_id: int) -> Dict[str, Any]:
        db.delete_candidate(candidate_id)
        return {"status": "DELETED", "candidate_id": candidate_id}

    @app.get("/api/jobs")
    async def list_jobs() -> Dict[str, Any]:
        return {"items": db.list_jobs()}

    @app.post("/api/jobs", status_code=201)
    async def create_job(payload: JobPayload) -> Dict[str, Any]:
        temp = JobPosting(
            job_id=payload.job_id,
            title=payload.title,
            department=payload.department,
            required_skills=payload.required_skills,
            description=payload.description,
            min_gpa=payload.min_gpa,
            embedding_dim=embedder.dim,
        )
        temp.validate()
        blob = embedder.encode_to_bytes(temp.to_embedding_text())
        saved = db.create_job(
            JobPosting(
                job_id=temp.job_id,
                title=temp.title,
                department=temp.department,
                required_skills=temp.required_skills,
                description=temp.description,
                min_gpa=temp.min_gpa,
                embedding=blob,
                embedding_dim=embedder.dim,
            )
        )
        return {"status": "CREATED", "job_id": saved.job_id, "embedding_dim": saved.embedding_dim}

    @app.put("/api/jobs/{job_id}")
    async def update_job(job_id: int, payload: JobPayload) -> Dict[str, Any]:
        if job_id != payload.job_id:
            raise ValidationError("Path job_id must match payload job_id.")
        temp = JobPosting(
            job_id=job_id,
            title=payload.title,
            department=payload.department,
            required_skills=payload.required_skills,
            description=payload.description,
            min_gpa=payload.min_gpa,
            embedding_dim=embedder.dim,
        )
        temp.validate()
        blob = embedder.encode_to_bytes(temp.to_embedding_text())
        saved = db.update_job(
            JobPosting(
                job_id=temp.job_id,
                title=temp.title,
                department=temp.department,
                required_skills=temp.required_skills,
                description=temp.description,
                min_gpa=temp.min_gpa,
                embedding=blob,
                embedding_dim=embedder.dim,
            )
        )
        return {"status": "UPDATED", "job_id": saved.job_id, "embedding_dim": saved.embedding_dim}

    @app.delete("/api/jobs/{job_id}")
    async def delete_job(job_id: int) -> Dict[str, Any]:
        db.delete_job(job_id)
        return {"status": "DELETED", "job_id": job_id}

    @app.post("/api/benchmark/run")
    async def run_benchmark(payload: BenchmarkPayload) -> Dict[str, Any]:
        if not payload.sizes or any(s <= 0 or s > 50000 for s in payload.sizes):
            raise ValidationError("Benchmark sizes must be between 1 and 50,000.")
        return benchmark_runner.run_matrix(
            query_text=payload.query_text,
            min_gpa=payload.min_gpa,
            sizes=payload.sizes,
            restore_original=True,
        )

    @app.get("/api/benchmark/history")
    async def benchmark_history(limit: int = 20) -> Dict[str, Any]:
        return {"items": db.list_benchmarks(limit=limit)}

    @app.post("/api/datasets/seed")
    async def seed_dataset(payload: SeedPayload) -> Dict[str, Any]:
        if payload.count not in (100, 1000, 10000):
            raise ValidationError("Supported dataset sizes are 100, 1000, or 10000.")
        inserted = db.bulk_replace_candidates(generate_candidates(payload.count, embedder, seed=42))
        if payload.indexed:
            db.apply_indexes()
        else:
            db.drop_indexes()
        return {"candidates": inserted, "indexed": db.has_indexes()}

    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    return app


app = create_app()
