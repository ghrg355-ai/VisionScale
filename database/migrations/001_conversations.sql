CREATE TABLE conversation_metadata (
    conversation_id TEXT PRIMARY KEY REFERENCES conversations(id),
    owner_account_id INTEGER REFERENCES auth_accounts(id),
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at TEXT,
    revision INTEGER NOT NULL DEFAULT 1 CHECK(revision>=1)
);
INSERT INTO conversation_metadata(conversation_id,updated_at) SELECT id,created_at FROM conversations;
CREATE TRIGGER conversation_metadata_insert AFTER INSERT ON conversations
BEGIN
    INSERT INTO conversation_metadata(conversation_id,updated_at) VALUES (NEW.id,NEW.created_at);
END;
CREATE TRIGGER conversation_metadata_update AFTER UPDATE ON conversations
BEGIN
    UPDATE conversation_metadata SET updated_at=CURRENT_TIMESTAMP,revision=revision+1 WHERE conversation_id=NEW.id;
END;
