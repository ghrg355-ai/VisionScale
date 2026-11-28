"""Structured research reports from manually assessed evidence."""
def build_report(question, evidence):
    sources={}
    findings=[]
    for eid,title,url,excerpt,rating,assessment in evidence:
        if url not in sources:
            sources[url]={"number":len(sources)+1,"title":title,"url":url}
        findings.append({"evidence_id":eid,"reference":sources[url]["number"],"excerpt":excerpt,"reliability":rating,"assessment":assessment})
    return {"question":question,"findings":findings,"references":list(sources.values()),"limitations":["Evidence and reliability ratings are administrator supplied, not independently verified.","This report organizes evidence; it does not establish that claims are true."],"status":"draft"}
