CREATE TABLE research_skill_proposals (
    id TEXT PRIMARY KEY NOT NULL,
    owner_id TEXT NOT NULL,
    skill_name TEXT NOT NULL CHECK(length(skill_name) BETWEEN 1 AND 80),
    objective TEXT NOT NULL CHECK(length(objective) BETWEEN 1 AND 1000),
    draft_id TEXT NOT NULL,
    report_sha256 TEXT NOT NULL,
    spec_json TEXT NOT NULL CHECK(length(spec_json) BETWEEN 2 AND 100000),
    spec_sha256 TEXT NOT NULL CHECK(length(spec_sha256)=64 AND spec_sha256 NOT GLOB '*[^0-9a-f]*'),
    version INTEGER NOT NULL CHECK(version>=1),
    parent_id TEXT REFERENCES research_skill_proposals(id),
    status TEXT NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','rejected')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(draft_id,owner_id) REFERENCES research_drafts(id,owner_id),
    UNIQUE(owner_id,skill_name,version),
    UNIQUE(owner_id,spec_sha256)
);
CREATE INDEX research_skill_proposals_owner ON research_skill_proposals(owner_id,created_at);
