-- Engine 1: Data & Integrity (3NF Relational Schema)
-- TalentMesh — Candidate Semantic Matching System (24EBCP302 Theme 2)

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS candidate (
    candidate_id    INTEGER PRIMARY KEY,
    name            TEXT    NOT NULL CHECK (length(trim(name)) > 0),
    branch          TEXT    NOT NULL DEFAULT 'B.Tech CSE',
    skills          TEXT    NOT NULL CHECK (length(trim(skills)) > 0),
    summary         TEXT    NOT NULL DEFAULT '',
    gpa             REAL    NOT NULL CHECK (gpa >= 0.0 AND gpa <= 10.0),
    graduation_year INTEGER NOT NULL CHECK (graduation_year BETWEEN 2000 AND 2040),
    email           TEXT    NOT NULL DEFAULT '',
    headline        TEXT    NOT NULL DEFAULT '',
    languages       TEXT    NOT NULL DEFAULT '',
    frameworks      TEXT    NOT NULL DEFAULT '',
    projects        TEXT    NOT NULL DEFAULT '',
    certifications  TEXT    NOT NULL DEFAULT '',
    experience_months INTEGER NOT NULL DEFAULT 0,
    portfolio_url   TEXT    NOT NULL DEFAULT '',
    embedding       BLOB    NOT NULL,
    embedding_dim   INTEGER NOT NULL CHECK (embedding_dim > 0),
    is_synthetic    INTEGER NOT NULL DEFAULT 1 CHECK (is_synthetic IN (0, 1)),
    created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS job_posting (
    job_id          INTEGER PRIMARY KEY,
    title           TEXT    NOT NULL CHECK (length(trim(title)) > 0),
    department      TEXT    NOT NULL DEFAULT 'Engineering',
    required_skills TEXT    NOT NULL CHECK (length(trim(required_skills)) > 0),
    description     TEXT    NOT NULL DEFAULT '',
    min_gpa         REAL    NOT NULL DEFAULT 0.0 CHECK (min_gpa >= 0.0 AND min_gpa <= 10.0),
    embedding       BLOB    NOT NULL,
    embedding_dim   INTEGER NOT NULL CHECK (embedding_dim > 0),
    created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS benchmark_run (
    run_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    dataset_size    INTEGER NOT NULL CHECK (dataset_size > 0),
    indexed         INTEGER NOT NULL CHECK (indexed IN (0, 1)),
    query_text      TEXT    NOT NULL,
    min_gpa_applied REAL    NOT NULL DEFAULT 0.0,
    db_fetch_ms     REAL    NOT NULL CHECK (db_fetch_ms >= 0.0),
    scoring_ms      REAL    NOT NULL CHECK (scoring_ms >= 0.0),
    ranking_ms      REAL    NOT NULL CHECK (ranking_ms >= 0.0),
    total_ms        REAL    NOT NULL CHECK (total_ms >= 0.0),
    created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS search_log (
    log_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    query_text      TEXT    NOT NULL,
    min_gpa         REAL    NOT NULL DEFAULT 0.0,
    top_k           INTEGER NOT NULL CHECK (top_k > 0),
    semantic_count  INTEGER NOT NULL CHECK (semantic_count >= 0),
    like_count      INTEGER NOT NULL CHECK (like_count >= 0),
    total_ms        REAL    NOT NULL CHECK (total_ms >= 0.0),
    created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);
