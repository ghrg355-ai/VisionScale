CREATE TABLE conversation_organization (
    conversation_id TEXT PRIMARY KEY REFERENCES conversations(id),
    folder TEXT NOT NULL DEFAULT '',
    tags TEXT NOT NULL DEFAULT '[]',
    previous_archived INTEGER NOT NULL DEFAULT 0 CHECK(previous_archived IN (0,1))
);
CREATE INDEX conversation_organization_folder ON conversation_organization(folder);
