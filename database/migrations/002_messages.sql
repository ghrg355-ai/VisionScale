CREATE TABLE message_records (
    id TEXT PRIMARY KEY,
    request_id TEXT NOT NULL REFERENCES conversation_messages(request_id),
    role TEXT NOT NULL CHECK(role IN ('user','assistant')),
    created_at TEXT NOT NULL,
    UNIQUE(request_id,role)
);
INSERT INTO message_records(id,request_id,role,created_at) SELECT cm.request_id||':user',cm.request_id,'user',c.created_at FROM conversation_messages cm JOIN communications c ON c.request_id=cm.request_id;
INSERT INTO message_records(id,request_id,role,created_at) SELECT cm.request_id||':assistant',cm.request_id,'assistant',c.created_at FROM conversation_messages cm JOIN communications c ON c.request_id=cm.request_id;
CREATE TRIGGER message_records_insert AFTER INSERT ON conversation_messages
BEGIN
    INSERT INTO message_records(id,request_id,role,created_at) SELECT NEW.request_id||':user',NEW.request_id,'user',created_at FROM communications WHERE request_id=NEW.request_id;
    INSERT INTO message_records(id,request_id,role,created_at) SELECT NEW.request_id||':assistant',NEW.request_id,'assistant',created_at FROM communications WHERE request_id=NEW.request_id;
    UPDATE conversation_metadata SET updated_at=CURRENT_TIMESTAMP,revision=revision+1 WHERE conversation_id=NEW.conversation_id;
END;
CREATE VIEW conversation_message_details AS SELECT m.id,cm.conversation_id,m.request_id,m.role,CASE m.role WHEN 'user' THEN c.prompt ELSE c.response END AS content,m.created_at,c.status FROM message_records m JOIN conversation_messages cm ON cm.request_id=m.request_id JOIN communications c ON c.request_id=m.request_id;
