"""Invalidate active queued inference when its advisory context authority changes."""

def schema(con):
    # Queued jobs have not captured context yet. Processing jobs may already
    # have disclosed excerpts to the local model; prevent further publication.
    cancel="UPDATE messaging_jobs SET status='cancelled',response=NULL,updated_at=CURRENT_TIMESTAMP WHERE status='processing'"
    rules=(
        ("memory_config","UPDATE","OLD.enabled IS NOT NEW.enabled",""),
        ("long_memory","UPDATE","(OLD.approved=1 OR NEW.approved=1) AND (OLD.approved IS NOT NEW.approved OR OLD.content IS NOT NEW.content OR OLD.category IS NOT NEW.category OR OLD.priority IS NOT NEW.priority OR OLD.conversation_id IS NOT NEW.conversation_id)"," AND conversation_id IN (OLD.conversation_id,NEW.conversation_id)"),
        ("long_memory","DELETE","OLD.approved=1"," AND conversation_id=OLD.conversation_id"),
        ("long_memory","INSERT","NEW.approved=1"," AND conversation_id=NEW.conversation_id"),
        ("knowledge","UPDATE","(OLD.approved=1 OR NEW.approved=1) AND (OLD.approved IS NOT NEW.approved OR OLD.content IS NOT NEW.content OR OLD.title IS NOT NEW.title OR OLD.category IS NOT NEW.category OR OLD.level IS NOT NEW.level OR OLD.source_id IS NOT NEW.source_id)",""),
        ("knowledge","DELETE","OLD.approved=1",""),
        ("knowledge","INSERT","NEW.approved=1",""),
        ("knowledge_sources","UPDATE","(OLD.url IS NOT NEW.url OR OLD.title IS NOT NEW.title) AND EXISTS (SELECT 1 FROM knowledge WHERE source_id=OLD.id AND approved=1)",""),
    )
    for table,event,condition,scope in rules:
        con.execute(f"CREATE TRIGGER IF NOT EXISTS p03_context_{table}_{event.lower()} AFTER {event} ON {table} WHEN {condition} BEGIN {cancel}{scope}; END")
