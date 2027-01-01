"""FastAPI application factory, startup model warm-up (NFR-01), and REST API (FR-13)."""

from __future__ import annotations

import hashlib
import hmac
import os
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from src.engine1_db.blob_sync import BlobSQLiteSync
from src.engine1_db.db_manager import DatabaseManager
from src.engine1_db.synthetic_generator import generate_candidates, generate_jobs
from src.engine2_logic.embedder import Embedder
from src.engine2_logic.models import Candidate, DomainError, JobPosting, ValidationError
from src.engine2_logic.ranker import CandidateRanker
from src.engine2_logic.scorer import CosineScorer
from src.engine4_tests.benchmark_runner import BenchmarkRunner

ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "talentmesh2026")
SESSION_SECRET = os.environ.get("SESSION_SECRET", "talentmesh-local-hmac-key-v1")


def _sign_admin_token(username: str) -> str:
    sig = hmac.new(SESSION_SECRET.encode("utf-8"), username.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{username}.{sig}"


def _verify_admin_token(token: Optional[str]) -> bool:
    if not token or "." not in token:
        return False
    username, sig = token.split(".", 1)
    expected = hmac.new(SESSION_SECRET.encode("utf-8"), username.encode("utf-8"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig, expected) and username == ADMIN_USERNAME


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
    candidate_id: Optional[int] = None
    name: str
    branch: str = "B.Tech CSE"
    skills: str
    summary: str = ""
    gpa: float
    graduation_year: int = 2026
    email: str = ""
    headline: str = ""
    languages: str = ""
    frameworks: str = ""
    projects: str = ""
    certifications: str = ""
    experience_months: int = 0
    portfolio_url: str = ""
    is_synthetic: int = 0


class AdminLoginPayload(BaseModel):
    username: str
    password: str


class UserMatchJobsPayload(BaseModel):
    candidate_id: Optional[int] = None
    skills: str = ""
    headline: str = ""
    languages: str = ""
    frameworks: str = ""
    projects: str = ""
    certifications: str = ""
    summary: str = ""
    gpa: float = 0.0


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
    blob_sync = BlobSQLiteSync(resolved_db) if db_path is None else BlobSQLiteSync(resolved_db, token="")
    if blob_sync.enabled:
        blob_sync.pull_if_newer(force=True)

    embedder = Embedder()
    db = DatabaseManager(resolved_db)
    ranker = CandidateRanker(db, embedder)
    benchmark_runner = BenchmarkRunner(db, embedder)

    seeded = False
    if auto_seed:
        if db.count_candidates() == 0:
            db.bulk_replace_candidates(generate_candidates(seed_count, embedder, seed=42))
            db.apply_indexes()
            seeded = True
        if db.count_jobs() == 0:
            db.bulk_replace_jobs(generate_jobs(embedder))
            seeded = True
    if seeded and blob_sync.enabled:
        blob_sync.push()

    app.state.embedder = embedder
    app.state.db = db
    app.state.ranker = ranker
    app.state.benchmark_runner = benchmark_runner
    app.state.blob_sync = blob_sync

    @app.middleware("http")
    async def persistence_and_nocache_middleware(request: Request, call_next):
        path = request.url.path
        is_api = path.startswith("/api/")
        is_write = request.method in ("POST", "PUT", "DELETE") and (
            path.startswith("/api/candidates")
            or path.startswith("/api/jobs")
            or path == "/api/datasets/seed"
            or path == "/api/benchmark/run"
        )
        if is_api and blob_sync.enabled and not path.startswith("/api/admin/"):
            updated = blob_sync.pull_if_newer(force=True)
            if updated:
                db._init_schema()
        response = await call_next(request)
        if is_write and response.status_code < 400 and blob_sync.enabled:
            blob_sync.push()
        if is_api:
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response.headers["Pragma"] = "no-cache"
        return response

    @app.exception_handler(DomainError)
    async def domain_error_handler(_: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"error": str(exc)})

    @app.get("/")
    async def root_page() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/admin")
    async def admin_page() -> FileResponse:
        return FileResponse(STATIC_DIR / "admin.html")

    @app.post("/api/admin/login")
    async def admin_login(payload: AdminLoginPayload) -> JSONResponse:
        if payload.username.strip() != ADMIN_USERNAME or payload.password != ADMIN_PASSWORD:
            return JSONResponse(status_code=401, content={"error": "Invalid admin username or password."})
        token = _sign_admin_token(ADMIN_USERNAME)
        resp = JSONResponse({"authenticated": True, "username": ADMIN_USERNAME, "role": "admin"})
        resp.set_cookie("tm_admin", token, httponly=True, samesite="lax", max_age=86400 * 7)
        return resp

    @app.post("/api/admin/logout")
    async def admin_logout() -> JSONResponse:
        resp = JSONResponse({"authenticated": False})
        resp.delete_cookie("tm_admin")
        return resp

    @app.get("/api/admin/session")
    async def admin_session(request: Request) -> Dict[str, Any]:
        token = request.cookies.get("tm_admin") or request.headers.get("X-Admin-Token")
        authed = _verify_admin_token(token)
        return {"authenticated": authed, "username": ADMIN_USERNAME if authed else None}

    @app.post("/api/user/match-jobs")
    async def match_jobs_for_user(payload: UserMatchJobsPayload) -> Dict[str, Any]:
        if payload.candidate_id is not None:
            c = db.get_candidate(payload.candidate_id)
            profile_text = c.to_embedding_text()
            gpa = c.gpa
        else:
            temp_parts = [f"Skills: {payload.skills.strip()}."]
            if payload.headline.strip(): temp_parts.append(f"Role: {payload.headline.strip()}.")
            if payload.languages.strip(): temp_parts.append(f"Languages: {payload.languages.strip()}.")
            if payload.frameworks.strip(): temp_parts.append(f"Frameworks: {payload.frameworks.strip()}.")
            if payload.projects.strip(): temp_parts.append(f"Projects: {payload.projects.strip()}.")
            if payload.certifications.strip(): temp_parts.append(f"Certifications: {payload.certifications.strip()}.")
            if payload.summary.strip(): temp_parts.append(f"Summary: {payload.summary.strip()}")
            profile_text = " ".join(temp_parts).strip()
            gpa = float(payload.gpa or 0.0)
        if not profile_text or profile_text == "Skills: .":
            raise ValidationError("Please provide skills or technical details to match jobs.")
        user_vec = embedder.encode(profile_text)
        jobs = db.fetch_jobs()
        matches = []
        for j in jobs:
            j_vec = embedder.decode_bytes(j["embedding"])
            raw = CosineScorer.cosine_manual(user_vec, j_vec)
            score_4dp = round(raw, 4)
            matches.append({
                "job_id": j["job_id"],
                "title": j["title"],
                "department": j["department"],
                "required_skills": j["required_skills"],
                "description": j["description"],
                "min_gpa": j["min_gpa"],
                "eligible": gpa >= float(j["min_gpa"]),
                "score_4dp": score_4dp,
                "similarity_pct": round(score_4dp * 100.0, 1),
            })
        matches.sort(key=lambda m: (not m["eligible"], -m["score_4dp"], m["job_id"]))
        return {"matches": matches}

    @app.get("/api/health")
    async def health() -> Dict[str, Any]:
        return {
            "status": "ok",
            "brand": "TalentMesh",
            "embedder_backend": embedder.backend_name,
            "embedding_dim": embedder.dim,
            "candidates": db.count_candidates(),
            "jobs": db.count_jobs(),
            "persistent_storage": blob_sync.enabled,
            "last_pull_status": blob_sync.last_pull_status,
            "last_push_status": blob_sync.last_push_status,
            "storage_error": blob_sync.last_error,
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
            "email": c.email,
            "headline": c.headline,
            "languages": c.languages,
            "frameworks": c.frameworks,
            "projects": c.projects,
            "certifications": c.certifications,
            "experience_months": c.experience_months,
            "portfolio_url": c.portfolio_url,
            "is_synthetic": c.is_synthetic,
            "embedding_dim": c.embedding_dim,
            "created_at": c.created_at,
        }

    @app.post("/api/candidates", status_code=201)
    async def create_candidate(payload: CandidatePayload) -> Dict[str, Any]:
        cid = int(payload.candidate_id) if payload.candidate_id is not None else db.next_candidate_id()
        temp = Candidate(
            candidate_id=cid,
            name=payload.name,
            branch=payload.branch,
            skills=payload.skills,
            summary=payload.summary,
            gpa=payload.gpa,
            graduation_year=payload.graduation_year,
            email=payload.email,
            headline=payload.headline,
            languages=payload.languages,
            frameworks=payload.frameworks,
            projects=payload.projects,
            certifications=payload.certifications,
            experience_months=payload.experience_months,
            portfolio_url=payload.portfolio_url,
            embedding_dim=embedder.dim,
            is_synthetic=int(payload.is_synthetic),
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
                email=temp.email,
                headline=temp.headline,
                languages=temp.languages,
                frameworks=temp.frameworks,
                projects=temp.projects,
                certifications=temp.certifications,
                experience_months=temp.experience_months,
                portfolio_url=temp.portfolio_url,
                embedding=blob,
                embedding_dim=embedder.dim,
                is_synthetic=temp.is_synthetic,
            )
        )
        return {
            "status": "CREATED",
            "candidate_id": saved.candidate_id,
            "name": saved.name,
            "embedding_dim": saved.embedding_dim,
            "total_candidates": db.count_candidates(),
            "concepts": embedder.explain_concepts(saved.to_embedding_text(), top_n=4),
        }

    @app.put("/api/candidates/{candidate_id}")
    async def update_candidate(candidate_id: int, payload: CandidatePayload) -> Dict[str, Any]:
        if payload.candidate_id is not None and candidate_id != payload.candidate_id:
            raise ValidationError("Path candidate_id must match payload candidate_id.")
        temp = Candidate(
            candidate_id=candidate_id,
            name=payload.name,
            branch=payload.branch,
            skills=payload.skills,
            summary=payload.summary,
            gpa=payload.gpa,
            graduation_year=payload.graduation_year,
            email=payload.email,
            headline=payload.headline,
            languages=payload.languages,
            frameworks=payload.frameworks,
            projects=payload.projects,
            certifications=payload.certifications,
            experience_months=payload.experience_months,
            portfolio_url=payload.portfolio_url,
            embedding_dim=embedder.dim,
            is_synthetic=int(payload.is_synthetic),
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
                email=temp.email,
                headline=temp.headline,
                languages=temp.languages,
                frameworks=temp.frameworks,
                projects=temp.projects,
                certifications=temp.certifications,
                experience_months=temp.experience_months,
                portfolio_url=temp.portfolio_url,
                embedding=blob,
                embedding_dim=embedder.dim,
                is_synthetic=temp.is_synthetic,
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
        return {
            "status": "DELETED",
            "candidate_id": candidate_id,
            "total_candidates": db.count_candidates(),
        }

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
