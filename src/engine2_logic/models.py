"""Domain models and custom exceptions shared across Engines 1, 2, and 3."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


class DomainError(Exception):
    """Base domain exception with HTTP status hint."""

    status_code: int = 400


class ValidationError(DomainError):
    """Raised when input fields violate domain rules (FR-03)."""

    status_code = 400


class DuplicateRecordError(DomainError):
    """Raised on duplicate candidate_id or job_id (FR-03)."""

    status_code = 409


class EntityNotFoundError(DomainError):
    """Raised when a requested candidate or job does not exist."""

    status_code = 404


class EmbeddingError(DomainError):
    """Raised when embedding generation fails on empty or invalid text."""

    status_code = 400


@dataclass(frozen=True)
class Candidate:
    """Normalized candidate record stored in Engine 1 and ranked in Engine 2."""

    candidate_id: int
    name: str
    skills: str
    summary: str
    gpa: float
    graduation_year: int
    branch: str = "B.Tech CSE"
    email: str = ""
    headline: str = ""
    languages: str = ""
    frameworks: str = ""
    projects: str = ""
    certifications: str = ""
    experience_months: int = 0
    portfolio_url: str = ""
    embedding: Optional[bytes] = None
    embedding_dim: int = 128
    is_synthetic: int = 1
    created_at: str = ""

    def validate(self) -> None:
        if self.candidate_id is None or int(self.candidate_id) <= 0:
            raise ValidationError("candidate_id must be a positive integer.")
        if not self.name or not self.name.strip():
            raise ValidationError("Candidate name is required.")
        if not self.skills or not self.skills.strip():
            raise ValidationError("Candidate skills are required.")
        if self.gpa is None or not (0.0 <= float(self.gpa) <= 10.0):
            raise ValidationError("GPA must be between 0.0 and 10.0.")
        if self.graduation_year is None or not (2000 <= int(self.graduation_year) <= 2040):
            raise ValidationError("graduation_year must be between 2000 and 2040.")
        if self.experience_months is not None and int(self.experience_months) < 0:
            raise ValidationError("experience_months cannot be negative.")

    def to_embedding_text(self) -> str:
        parts = [f"Skills: {self.skills.strip()}."]
        if self.headline.strip():
            parts.append(f"Role: {self.headline.strip()}.")
        if self.languages.strip():
            parts.append(f"Languages: {self.languages.strip()}.")
        if self.frameworks.strip():
            parts.append(f"Frameworks: {self.frameworks.strip()}.")
        if self.projects.strip():
            parts.append(f"Projects: {self.projects.strip()}.")
        if self.certifications.strip():
            parts.append(f"Certifications: {self.certifications.strip()}.")
        parts.append(f"Summary: {self.summary.strip()}")
        return " ".join(parts)


@dataclass(frozen=True)
class JobPosting:
    """Job posting record used for semantic candidate matching."""

    job_id: int
    title: str
    required_skills: str
    description: str
    min_gpa: float = 0.0
    department: str = "Engineering"
    embedding: Optional[bytes] = None
    embedding_dim: int = 128
    created_at: str = ""

    def validate(self) -> None:
        if self.job_id is None or int(self.job_id) <= 0:
            raise ValidationError("job_id must be a positive integer.")
        if not self.title or not self.title.strip():
            raise ValidationError("Job title is required.")
        if not self.required_skills or not self.required_skills.strip():
            raise ValidationError("Required skills are required.")
        if self.min_gpa is None or not (0.0 <= float(self.min_gpa) <= 10.0):
            raise ValidationError("min_gpa must be between 0.0 and 10.0.")

    def to_embedding_text(self) -> str:
        return (
            f"Title: {self.title.strip()}. "
            f"Required skills: {self.required_skills.strip()}. "
            f"Description: {self.description.strip()}"
        )


@dataclass(frozen=True)
class RankedCandidate:
    """Single ranked candidate entry returned by Engine 2."""

    rank: int
    candidate_id: int
    name: str
    branch: str
    skills: str
    summary: str
    gpa: float
    graduation_year: int
    raw_score: float
    score_4dp: float
    similarity_pct: float
    matched_concepts: List[str] = field(default_factory=list)
    db_row_position: int = 0
    found_by_like: bool = False
    email: str = ""


@dataclass(frozen=True)
class BaselineLikeCandidate:
    """SQL LIKE baseline candidate entry for side-by-side FR-10 comparison."""

    rank: int
    candidate_id: int
    name: str
    branch: str
    skills: str
    gpa: float
    graduation_year: int
