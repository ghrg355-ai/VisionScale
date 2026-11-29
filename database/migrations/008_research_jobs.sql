CREATE TABLE private_research_jobs (
    id TEXT PRIMARY KEY NOT NULL,
    owner_id TEXT NOT NULL,
    command TEXT NOT NULL CHECK(command IN ('research','skill-research')),
    topic TEXT NOT NULL CHECK(length(topic) BETWEEN 1 AND 4000),
    status TEXT NOT NULL DEFAULT 'queued' CHECK(status IN ('queued','running','completed','failed')),
    draft_id TEXT REFERENCES research_drafts(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX private_research_jobs_owner ON private_research_jobs(owner_id,created_at);
