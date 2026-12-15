-- Toggleable B-Tree Indexes for T2-03 Benchmark Evaluation
CREATE INDEX IF NOT EXISTS idx_candidate_gpa ON candidate(gpa);
CREATE INDEX IF NOT EXISTS idx_candidate_grad_year ON candidate(graduation_year);
