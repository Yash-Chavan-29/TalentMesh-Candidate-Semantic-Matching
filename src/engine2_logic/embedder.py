"""OOP Embedder transforming candidate/job/query text into normalized vectors."""

from __future__ import annotations

import hashlib
import os
import re
from typing import Dict, Iterable, List, Sequence, Tuple

import numpy as np

from src.engine2_logic.models import EmbeddingError


# Curated conceptual skill axes so semantically related terms (e.g., "Node.js" and
# "Backend JavaScript", or "Machine Learning" and "Data Science") share dense axes
# even when exact substrings are absent.
CONCEPT_AXES: List[Tuple[str, Dict[str, float]]] = [
    (
        "Backend JavaScript & Node",
        {
            "backend javascript": 2.4,
            "node.js": 2.3,
            "nodejs": 2.3,
            "node": 1.6,
            "express": 2.0,
            "expressjs": 2.0,
            "nestjs": 1.9,
            "fastify": 1.8,
            "server-side js": 2.1,
            "rest api": 1.1,
            "backend": 1.0,
            "javascript": 0.9,
            "typescript": 0.7,
        },
    ),
    (
        "Machine Learning & Data Science",
        {
            "machine learning": 2.3,
            "data science": 2.3,
            "ml": 2.0,
            "deep learning": 1.9,
            "scikit-learn": 2.0,
            "sklearn": 2.0,
            "tensorflow": 1.9,
            "pytorch": 1.9,
            "pandas": 1.6,
            "numpy": 1.4,
            "predictive modeling": 1.8,
            "ai": 1.4,
            "nlp": 1.5,
            "statistics": 1.3,
        },
    ),
    (
        "Frontend Web & UI Engineering",
        {
            "frontend": 2.1,
            "react": 2.2,
            "reactjs": 2.2,
            "next.js": 2.0,
            "nextjs": 2.0,
            "vue": 1.8,
            "angular": 1.8,
            "html": 1.4,
            "css": 1.4,
            "tailwind": 1.6,
            "ui engineering": 2.0,
            "web interface": 1.7,
            "typescript": 1.1,
            "javascript": 1.0,
        },
    ),
    (
        "Databases & SQL Systems",
        {
            "sql": 2.1,
            "dbms": 2.2,
            "relational database": 2.2,
            "postgresql": 2.1,
            "postgres": 2.0,
            "mysql": 2.1,
            "sqlite": 1.9,
            "database design": 2.0,
            "indexing": 1.5,
            "mongodb": 1.4,
            "nosql": 1.4,
            "query optimization": 1.7,
        },
    ),
    (
        "Python Backend & APIs",
        {
            "python": 2.0,
            "fastapi": 2.2,
            "flask": 2.1,
            "django": 2.1,
            "rest api": 1.4,
            "backend": 1.2,
            "microservices": 1.1,
            "pytest": 1.0,
        },
    ),
    (
        "Java & Enterprise Backend",
        {
            "java": 2.2,
            "spring boot": 2.3,
            "spring": 1.9,
            "hibernate": 1.8,
            "jvm": 1.9,
            "enterprise backend": 2.0,
            "microservices": 1.3,
            "rest api": 1.0,
        },
    ),
    (
        "Cloud & DevOps Infrastructure",
        {
            "cloud": 2.0,
            "devops": 2.2,
            "docker": 2.2,
            "kubernetes": 2.2,
            "aws": 2.0,
            "gcp": 1.9,
            "azure": 1.9,
            "ci/cd": 2.0,
            "terraform": 1.9,
            "linux": 1.4,
            "containers": 1.8,
        },
    ),
    (
        "Data Structures & Algorithms",
        {
            "data structures": 2.3,
            "algorithms": 2.3,
            "dsa": 2.2,
            "competitive programming": 2.0,
            "c++": 1.6,
            "graph algorithms": 1.9,
            "dynamic programming": 1.9,
            "problem solving": 1.4,
        },
    ),
    (
        "Mobile App Development",
        {
            "mobile": 2.0,
            "android": 2.2,
            "kotlin": 2.2,
            "flutter": 2.2,
            "dart": 1.9,
            "react native": 2.1,
            "ios": 1.9,
            "swift": 2.0,
        },
    ),
    (
        "Cybersecurity & AppSec",
        {
            "cybersecurity": 2.3,
            "security": 1.9,
            "penetration testing": 2.1,
            "owasp": 2.2,
            "cryptography": 2.0,
            "network security": 2.1,
            "authentication": 1.5,
            "vulnerability": 1.8,
        },
    ),
    (
        "Data Engineering & Streaming",
        {
            "data engineering": 2.3,
            "spark": 2.1,
            "kafka": 2.1,
            "airflow": 2.0,
            "etl": 2.1,
            "data pipeline": 2.1,
            "warehouse": 1.7,
            "bigquery": 1.8,
        },
    ),
    (
        "QA Testing & Reliability",
        {
            "testing": 1.9,
            "qa": 2.1,
            "software testing": 2.2,
            "selenium": 2.1,
            "playwright": 2.1,
            "pytest": 1.8,
            "automation testing": 2.1,
            "sdlc": 1.5,
        },
    ),
    (
        "NLP & Generative AI",
        {
            "nlp": 2.2,
            "natural language processing": 2.4,
            "llm": 2.2,
            "embeddings": 2.2,
            "semantic search": 2.3,
            "transformers": 2.1,
            "rag": 2.1,
            "vector search": 2.2,
        },
    ),
    (
        "UI/UX & Product Design",
        {
            "ui/ux": 2.3,
            "figma": 2.3,
            "wireframing": 2.0,
            "prototyping": 2.0,
            "design systems": 2.1,
            "accessibility": 1.7,
            "user research": 1.9,
        },
    ),
    (
        "Systems & Embedded C",
        {
            "embedded": 2.2,
            "c programming": 2.0,
            "c": 1.3,
            "rust": 2.0,
            "operating systems": 2.1,
            "rtos": 2.2,
            "firmware": 2.2,
            "iot": 1.9,
        },
    ),
    (
        "Full-Stack Web Engineering",
        {
            "full-stack": 2.2,
            "fullstack": 2.2,
            "full stack": 2.2,
            "mern": 2.3,
            "web development": 1.9,
            "api integration": 1.5,
            "graphql": 1.6,
        },
    ),
]


class Embedder:
    """Encodes text into fixed-length L2-normalized float32 embeddings.

    Loads once at startup (NFR-01). Uses SentenceTransformers when explicitly
    enabled and installed, or the deterministic local SemanticConceptEmbedder
    by default for zero-latency, offline-safe concept matching.
    """

    def __init__(self, backend: str | None = None, dim: int = 128) -> None:
        self.dim = dim
        self._concept_count = len(CONCEPT_AXES)
        self._sbert_model = None
        requested = (backend or os.environ.get("EMBEDDER_BACKEND", "semantic_concept")).lower()

        if requested == "sbert":
            try:
                from sentence_transformers import SentenceTransformer  # type: ignore

                self._sbert_model = SentenceTransformer("all-MiniLM-L6-v2")
                self.backend_name = "sentence-transformers/all-MiniLM-L6-v2"
                self.dim = 384
            except Exception:
                self.backend_name = "semantic-concept-v1"
        else:
            self.backend_name = "semantic-concept-v1"

    def encode(self, text: str) -> np.ndarray:
        """Encode a single non-empty text string into an L2-normalized float32 vector."""
        if not text or not text.strip():
            raise EmbeddingError("Cannot generate embedding for empty text.")

        if self._sbert_model is not None:
            vec = self._sbert_model.encode([text], normalize_embeddings=True)[0]
            return np.asarray(vec, dtype=np.float32)

        return self._encode_concept_vector(text)

    def encode_to_bytes(self, text: str) -> bytes:
        """Encode text and serialize as raw float32 bytes for SQLite BLOB storage."""
        return self.encode(text).tobytes()

    def batch_encode_bytes(self, texts: Sequence[str]) -> List[bytes]:
        """Encode a batch of texts cleanly into serialized float32 byte blobs."""
        if self._sbert_model is not None:
            vecs = self._sbert_model.encode(list(texts), normalize_embeddings=True)
            return [np.asarray(v, dtype=np.float32).tobytes() for v in vecs]
        return [self.encode_to_bytes(t) for t in texts]

    def decode_bytes(self, blob: bytes) -> np.ndarray:
        """Deserialize stored float32 embedding bytes into a 1-D NumPy array."""
        return np.frombuffer(blob, dtype=np.float32)

    def explain_concepts(self, text: str, top_n: int = 3) -> List[str]:
        """Return the top active semantic concept labels present in a text."""
        norm_text = self._normalize(text)
        scored: List[Tuple[float, str]] = []
        for label, lexicon in CONCEPT_AXES:
            w = self._score_lexicon(norm_text, lexicon)
            if w > 0.0:
                scored.append((w, label))
        scored.sort(key=lambda item: (-item[0], item[1]))
        return [label for _, label in scored[:top_n]]

    def _encode_concept_vector(self, text: str) -> np.ndarray:
        vec = np.zeros(self.dim, dtype=np.float32)
        norm_text = self._normalize(text)

        # Part 1: Dense semantic concept axes (dominant semantic signal)
        for idx, (_, lexicon) in enumerate(CONCEPT_AXES):
            score = self._score_lexicon(norm_text, lexicon)
            if score > 0.0:
                # Spread each concept across two orthogonal slots for cleaner separation
                vec[idx * 2] = score
                vec[idx * 2 + 1] = score * 0.5

        # Part 2: Subword & token hashed features in remaining dimensions (subtle lexical signal)
        hash_start = self._concept_count * 2
        hash_width = self.dim - hash_start
        if hash_width > 0:
            tokens = re.findall(r"[a-z0-9\+\#\.]+", norm_text)
            for tok in tokens:
                digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=4).digest()
                bucket = hash_start + (int.from_bytes(digest, "little") % hash_width)
                vec[bucket] += 0.35

        norm = float(np.linalg.norm(vec))
        if norm > 0.0:
            vec /= norm
        return vec

    @staticmethod
    def _normalize(text: str) -> str:
        cleaned = text.lower().strip()
        return re.sub(r"\s+", " ", cleaned)

    @staticmethod
    def _score_lexicon(norm_text: str, lexicon: Dict[str, float]) -> float:
        total = 0.0
        for phrase, weight in lexicon.items():
            # Word-boundary aware match for short tokens like "c" or "ml"
            if len(phrase) <= 3:
                pattern = r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])"
                if re.search(pattern, norm_text):
                    total += weight
            else:
                if phrase in norm_text:
                    total += weight
        return total


def deserialize_matrix(blobs: Iterable[bytes], dim: int) -> np.ndarray:
    """Convert iterable of raw float32 blobs into a contiguous (N, dim) matrix."""
    blob_list = list(blobs)
    if not blob_list:
        return np.empty((0, dim), dtype=np.float32)
    joined = b"".join(blob_list)
    return np.frombuffer(joined, dtype=np.float32).reshape(len(blob_list), dim)
