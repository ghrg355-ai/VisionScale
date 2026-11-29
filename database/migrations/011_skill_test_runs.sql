CREATE TABLE research_skill_test_runs (
    id TEXT PRIMARY KEY NOT NULL,
    owner_id TEXT NOT NULL,
    proposal_id TEXT NOT NULL REFERENCES research_skill_proposals(id),
    proposal_sha256 TEXT NOT NULL,
    artifact_json TEXT NOT NULL CHECK(length(artifact_json)<=20000),
    artifact_sha256 TEXT NOT NULL CHECK(length(artifact_sha256)=64 AND artifact_sha256 NOT GLOB '*[^0-9a-f]*'),
    report_json TEXT NOT NULL CHECK(length(report_json)<=100000),
    report_sha256 TEXT NOT NULL CHECK(length(report_sha256)=64 AND report_sha256 NOT GLOB '*[^0-9a-f]*'),
    status TEXT NOT NULL CHECK(status IN ('passed','failed')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX research_skill_test_runs_owner ON research_skill_test_runs(owner_id,proposal_id,created_at);
