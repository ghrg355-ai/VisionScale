ALTER TABLE research_drafts ADD COLUMN category TEXT NOT NULL DEFAULT 'uncategorized' CHECK(length(category) BETWEEN 1 AND 100);
CREATE TABLE research_knowledge_versions (
    id TEXT PRIMARY KEY NOT NULL,
    owner_id TEXT NOT NULL,
    draft_id TEXT NOT NULL,
    candidate_id TEXT NOT NULL,
    report_sha256 TEXT NOT NULL,
    content TEXT NOT NULL CHECK(length(content) BETWEEN 1 AND 500),
    content_sha256 TEXT NOT NULL,
    category TEXT NOT NULL,
    citations_json TEXT NOT NULL,
    review_note TEXT NOT NULL CHECK(length(review_note) BETWEEN 1 AND 2000),
    version INTEGER NOT NULL CHECK(version>=1),
    parent_id TEXT REFERENCES research_knowledge_versions(id),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    revoked_at TEXT,
    FOREIGN KEY(draft_id,owner_id) REFERENCES research_drafts(id,owner_id),
    UNIQUE(owner_id,content_sha256,version)
);
CREATE UNIQUE INDEX research_knowledge_active_digest ON research_knowledge_versions(owner_id,content_sha256) WHERE revoked_at IS NULL;
CREATE INDEX research_knowledge_owner_category ON research_knowledge_versions(owner_id,category,created_at);
