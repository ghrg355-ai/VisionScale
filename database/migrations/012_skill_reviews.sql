CREATE TABLE research_skill_reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id TEXT NOT NULL,
    proposal_id TEXT NOT NULL REFERENCES research_skill_proposals(id),
    proposal_sha256 TEXT NOT NULL,
    test_run_id TEXT REFERENCES research_skill_test_runs(id),
    test_report_sha256 TEXT,
    artifact_sha256 TEXT,
    decision TEXT NOT NULL CHECK(decision IN ('approved','rejected','changes_requested','revoked')),
    review_note TEXT NOT NULL CHECK(length(review_note) BETWEEN 1 AND 2000),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK(decision!='approved' OR (test_run_id IS NOT NULL AND test_report_sha256 IS NOT NULL AND artifact_sha256 IS NOT NULL))
);
CREATE INDEX research_skill_reviews_owner ON research_skill_reviews(owner_id,proposal_id,id);
