CREATE TABLE conversation_branches (
    conversation_id TEXT PRIMARY KEY REFERENCES conversations(id),
    source_conversation_id TEXT NOT NULL REFERENCES conversations(id),
    source_request_id TEXT NOT NULL REFERENCES conversation_messages(request_id),
    account_id INTEGER NOT NULL REFERENCES auth_accounts(id),
    action TEXT NOT NULL CHECK(action IN ('branch','edit','regenerate')),
    replacement_prompt TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX conversation_branches_source ON conversation_branches(source_conversation_id,source_request_id);
