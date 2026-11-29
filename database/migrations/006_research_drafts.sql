CREATE TABLE research_drafts (
    id TEXT PRIMARY KEY NOT NULL CHECK(length(id) BETWEEN 1 AND 128),
    owner_id TEXT NOT NULL CHECK(length(owner_id) BETWEEN 1 AND 128),
    question TEXT NOT NULL CHECK(length(question) BETWEEN 1 AND 4000),
    report_json TEXT NOT NULL CHECK(length(report_json) BETWEEN 2 AND 4000000),
    report_sha256 TEXT NOT NULL CHECK(length(report_sha256)=64 AND report_sha256 NOT GLOB '*[^0-9a-f]*'),
    status TEXT NOT NULL DEFAULT 'awaiting_review' CHECK(status IN ('awaiting_review','rejected')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(owner_id, report_sha256),
    UNIQUE(id, owner_id)
);
CREATE INDEX research_drafts_owner_created ON research_drafts(owner_id, created_at, id);
CREATE TABLE research_draft_sources (
    draft_id TEXT NOT NULL,
    owner_id TEXT NOT NULL,
    reference INTEGER NOT NULL CHECK(reference BETWEEN 1 AND 10),
    url TEXT NOT NULL CHECK(length(url) BETWEEN 1 AND 2048),
    title TEXT NOT NULL CHECK(length(title)<=300),
    source_text TEXT NOT NULL CHECK(length(source_text) BETWEEN 1 AND 50000),
    exact_source_sha256 TEXT NOT NULL CHECK(length(exact_source_sha256)=64 AND exact_source_sha256 NOT GLOB '*[^0-9a-f]*'),
    PRIMARY KEY(draft_id, reference),
    FOREIGN KEY(draft_id, owner_id) REFERENCES research_drafts(id, owner_id) ON DELETE CASCADE
);
