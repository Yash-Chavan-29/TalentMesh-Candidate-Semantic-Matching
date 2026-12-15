"""Deterministic synthetic dataset generator (100 and 10,000 unique anonymized candidates)."""

from __future__ import annotations

import random
from typing import List, Tuple

from src.engine2_logic.embedder import Embedder
from src.engine2_logic.models import Candidate, JobPosting


FIRST_NAMES = [
    "Aarav", "Diya", "Rohan", "Ananya", "Vikram", "Sneha", "Kabir", "Meera",
    "Arjun", "Priya", "Karan", "Neha", "Siddharth", "Isha", "Aditya", "Kavya",
    "Rahul", "Pooja", "Nikhil", "Tanvi", "Varun", "Riya", "Dev", "Shreya",
]

LAST_NAMES = [
    "Sharma", "Patel", "Mehta", "Nair", "Rao", "Kulkarni", "Joshi", "Desai",
    "Verma", "Reddy", "Iyer", "Menon", "Bhat", "Shetty", "Gowda", "Gupta",
    "Malhotra", "Kapoor", "Bansal", "Chopra", "Hegde", "Kamat", "Naik", "Sinha",
]

BRANCHES = ["B.Tech CSE", "B.Tech IT", "BCA", "B.Tech AI & ML", "MCA", "B.Tech ECE"]

ARCHETYPES: List[Tuple[str, str]] = [
    ("Node.js, Express, REST APIs, MongoDB", "Built scalable server-side JS microservices and auth endpoints."),
    ("Java, Python, Machine Learning, Scikit-learn", "Developed predictive classification pipelines and model evaluation scripts."),
    ("React, TypeScript, HTML, CSS, Tailwind", "Engineered accessible web interfaces and reusable component libraries."),
    ("Python, SQL, PostgreSQL, DBMS, Query Optimization", "Designed normalized relational schemas and B-tree indexing benchmarks."),
    ("Python, FastAPI, Flask, Docker, PostgreSQL", "Created containerized REST APIs with automated integration tests."),
    ("Java, Spring Boot, Hibernate, Microservices, MySQL", "Implemented enterprise JVM services with transaction guarantees."),
    ("Docker, Kubernetes, AWS, CI/CD, Linux", "Automated cloud deployments, container orchestration, and observability."),
    ("C++, Data Structures, Algorithms, Graph Algorithms", "Solved dynamic programming and graph optimization problems in contests."),
    ("Kotlin, Android, Jetpack Compose, SQLite", "Built offline-first mobile apps with clean architecture."),
    ("Flutter, Dart, Firebase, REST API", "Delivered cross-platform mobile experiences for campus workflows."),
    ("Cybersecurity, OWASP, Network Security, Cryptography", "Audited web applications for injection risks and auth flaws."),
    ("Apache Spark, Kafka, Airflow, ETL, BigQuery", "Constructed streaming data pipelines and batch warehouse jobs."),
    ("Pytest, Selenium, Playwright, QA, SDLC", "Authored regression suites, boundary matrices, and CI test gates."),
    ("NLP, Transformers, Embeddings, Vector Search, Python", "Built semantic retrieval pipelines using cosine similarity ranking."),
    ("Figma, UI/UX, Prototyping, Design Systems", "Crafted responsive user flows, design tokens, and usability studies."),
    ("C Programming, Embedded Systems, RTOS, IoT", "Programmed microcontroller firmware and low-latency sensor drivers."),
    ("MERN, Full-Stack, React, Node.js, GraphQL", "Shipped end-to-end web products from database schema to UI."),
    ("Data Science, Pandas, NumPy, TensorFlow, Statistics", "Analyzed large tabular datasets and trained neural baselines."),
]

CURATED_SHOWCASE: List[Tuple[int, str, str, str, str, float, int]] = [
    (1, "Aarav Sharma", "B.Tech CSE", "Java, Python, Machine Learning", "Built supervised ML classifiers, vector search prototypes, and Python data pipelines.", 9.4, 2025),
    (2, "Diya Patel", "B.Tech IT", "React, Node.js, Data Structures", "Full-stack engineer focused on server-side JavaScript APIs and responsive web apps.", 9.1, 2025),
    (3, "Rohan Mehta", "B.Tech CSE", "Python, SQL, AI", "Designed relational DBMS schemas, NLP models, and fast API backends.", 8.9, 2026),
    # Critical AC-01 showcase: contains "Node.js, Express" with ZERO occurrence of "Backend"
    (4, "Kabir Nair", "BCA", "Node.js, Express, MongoDB, REST API", "Created scalable web server APIs, middleware routing, and session security.", 8.8, 2025),
    (5, "Ananya Kulkarni", "B.Tech AI & ML", "Data Science, Pandas, PyTorch, NLP", "Trained transformer embeddings and evaluated cosine ranking metrics.", 9.2, 2025),
    (6, "Vikram Rao", "BCA", "PostgreSQL, MySQL, DBMS, Indexing", "Tuned relational queries, foreign keys, and transaction isolation levels.", 8.6, 2025),
    (7, "Sneha Joshi", "B.Tech CSE", "React, TypeScript, Figma, UI/UX", "Designed accessible dark/light design systems and front-end component libraries.", 8.7, 2026),
    (8, "Arjun Desai", "B.Tech IT", "Docker, Kubernetes, AWS, Terraform", "Automated zero-downtime cloud CI/CD pipelines and Linux infrastructure.", 8.5, 2025),
    (9, "Priya Iyer", "BCA", "Java, Spring Boot, Microservices, SQL", "Engineered high-throughput JVM REST services with strict input validation.", 8.4, 2026),
    (10, "Karan Verma", "B.Tech CSE", "Pytest, Playwright, Selenium, SDLC", "Built automated API & UI regression test harnesses and defect RCA logs.", 8.3, 2025),
]

CURATED_JOBS: List[Tuple[int, str, str, str, str, float]] = [
    (1, "Backend JavaScript Engineer", "Platform", "Backend JavaScript, REST APIs, Server-side JS", "Build low-latency server APIs and distributed web services.", 7.5),
    (2, "Data Science & ML Intern", "AI Labs", "Data Science, Predictive Modeling, Statistics", "Develop and evaluate ML models on structured and text datasets.", 8.0),
    (3, "Frontend UI Engineer", "Product", "Frontend, React, TypeScript, Design Systems", "Craft responsive, accessible web dashboards with light and dark modes.", 7.0),
    (4, "Database Systems Engineer", "Core Infra", "Relational Databases, DBMS, SQL, Query Optimization", "Design normalized schemas, constraints, and high-speed indexes.", 7.5),
    (5, "Cloud & DevOps Associate", "Infrastructure", "Cloud, Docker, Kubernetes, CI/CD", "Manage containerized deployments and automated delivery pipelines.", 7.0),
    (6, "NLP & Semantic Search Engineer", "Search Team", "NLP, Embeddings, Vector Search, Python", "Build meaning-aware search and deterministic ranking algorithms.", 8.0),
    (7, "Mobile App Developer", "Consumer", "Mobile, Android, Kotlin, Flutter", "Ship smooth cross-platform mobile applications.", 7.0),
    (8, "QA Automation Engineer", "Quality", "Software Testing, QA, Pytest, Automation Testing", "Build automated boundary, regression, and API validation suites.", 7.0),
]


def generate_candidates(count: int, embedder: Embedder, seed: int = 42) -> List[Candidate]:
    """Generate `count` unique, synthetic, anonymized candidate records with precomputed embeddings."""
    rng = random.Random(seed)
    records: List[Candidate] = []
    texts: List[str] = []

    showcase_limit = min(count, len(CURATED_SHOWCASE))
    for i in range(showcase_limit):
        cid, name, branch, skills, summary, gpa, grad_year = CURATED_SHOWCASE[i]
        c = Candidate(
            candidate_id=cid,
            name=name,
            branch=branch,
            skills=skills,
            summary=summary,
            gpa=gpa,
            graduation_year=grad_year,
            embedding_dim=embedder.dim,
            is_synthetic=1,
        )
        records.append(c)
        texts.append(c.to_embedding_text())

    for cid in range(showcase_limit + 1, count + 1):
        fname = FIRST_NAMES[(cid * 7 + rng.randint(0, 5)) % len(FIRST_NAMES)]
        lname = LAST_NAMES[(cid * 13 + rng.randint(0, 7)) % len(LAST_NAMES)]
        branch = BRANCHES[cid % len(BRANCHES)]
        skills, summary = ARCHETYPES[(cid + rng.randint(0, 2)) % len(ARCHETYPES)]
        gpa = round(rng.uniform(6.2, 9.8), 2)
        grad_year = rng.choice([2025, 2026, 2027])
        c = Candidate(
            candidate_id=cid,
            name=f"{fname} {lname} #{cid:04d}" if count > 100 else f"{fname} {lname}",
            branch=branch,
            skills=skills,
            summary=summary,
            gpa=gpa,
            graduation_year=grad_year,
            embedding_dim=embedder.dim,
            is_synthetic=1,
        )
        records.append(c)
        texts.append(c.to_embedding_text())

    blobs = embedder.batch_encode_bytes(texts)
    return [
        Candidate(
            candidate_id=c.candidate_id,
            name=c.name,
            branch=c.branch,
            skills=c.skills,
            summary=c.summary,
            gpa=c.gpa,
            graduation_year=c.graduation_year,
            embedding=blob,
            embedding_dim=embedder.dim,
            is_synthetic=1,
        )
        for c, blob in zip(records, blobs)
    ]


def generate_jobs(embedder: Embedder) -> List[JobPosting]:
    """Generate curated synthetic job postings with precomputed embeddings."""
    jobs: List[JobPosting] = []
    texts: List[str] = []
    for jid, title, dept, req_skills, desc, min_gpa in CURATED_JOBS:
        j = JobPosting(
            job_id=jid,
            title=title,
            department=dept,
            required_skills=req_skills,
            description=desc,
            min_gpa=min_gpa,
            embedding_dim=embedder.dim,
        )
        jobs.append(j)
        texts.append(j.to_embedding_text())

    blobs = embedder.batch_encode_bytes(texts)
    return [
        JobPosting(
            job_id=j.job_id,
            title=j.title,
            department=j.department,
            required_skills=j.required_skills,
            description=j.description,
            min_gpa=j.min_gpa,
            embedding=blob,
            embedding_dim=embedder.dim,
        )
        for j, blob in zip(jobs, blobs)
    ]
