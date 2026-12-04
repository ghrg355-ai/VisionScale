"""Immutable exchange branching, preserving original history."""
import secrets

def fork(con,cid,rid,account,action,replacement):
    source=con.execute("SELECT c.id,c.prompt,v.title FROM communications c JOIN conversation_messages m ON m.request_id=c.request_id JOIN conversations v ON v.id=m.conversation_id WHERE v.id=? AND c.request_id=? AND v.archived=0",(cid,rid)).fetchone()
    if not source: return None
    cutoff,prompt,title=source
    new=secrets.token_hex(16)
    con.execute("INSERT INTO conversations(id,title) VALUES (?,?)",(new,(title[:100]+" ("+action+")")[:120]))
    con.execute("UPDATE conversation_metadata SET owner_account_id=? WHERE conversation_id=?",(account,new))
    rows=con.execute("SELECT c.request_id FROM communications c JOIN conversation_messages m ON m.request_id=c.request_id WHERE m.conversation_id=? AND c.id "+("<=" if action=="branch" else "<")+" ? ORDER BY c.id LIMIT 1001",(cid,cutoff)).fetchall()
    if len(rows)>1000: raise ValueError("Branch exceeds 1000 exchanges")
    for (old,) in rows:
        fresh=secrets.token_hex(16)
        con.execute("INSERT INTO communications(request_id,prompt,response,department,model,status,duration_ms,created_at,personality,peer_sender) SELECT ?,prompt,response,department,model,status,duration_ms,created_at,personality,peer_sender FROM communications WHERE request_id=?",(fresh,old))
        con.execute("INSERT INTO conversation_messages(conversation_id,request_id) VALUES (?,?)",(new,fresh))
        from private_ai.memory.shared_retention import inherit_exclusion
        inherit_exclusion(con,old,fresh)
    con.execute("INSERT INTO conversation_branches(conversation_id,source_conversation_id,source_request_id,account_id,action,replacement_prompt) VALUES (?,?,?,?,?,?)",(new,cid,rid,account,action,replacement if action=="edit" else None))
    return new,replacement if action=="edit" else prompt
