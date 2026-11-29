CREATE TABLE research_skill_installations (
 id TEXT PRIMARY KEY NOT NULL,
 owner_id TEXT NOT NULL,
 proposal_id TEXT NOT NULL REFERENCES research_skill_proposals(id),
 review_id INTEGER NOT NULL REFERENCES research_skill_reviews(id),
 skill_name TEXT NOT NULL,
 artifact_sha256 TEXT NOT NULL,
 enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0,1)),
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(owner_id,review_id)
);
CREATE UNIQUE INDEX research_skill_enabled_name ON research_skill_installations(owner_id,skill_name) WHERE enabled=1;
