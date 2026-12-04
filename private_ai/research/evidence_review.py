"""Read-only comparison of a verified-integrity snapshot, not fact checking."""
import re
import unicodedata

def _norm(text):
    return " ".join(unicodedata.normalize("NFKC",text).casefold().split())

def _terms(text):
    return {word for word in re.findall(r"[^\W_]+",_norm(text)) if len(word)>=3 and not word.isdecimal()}

def _numbers(text):
    return set(re.findall(r"\d+(?:[.,]\d+)?",_norm(text)))

def _excerpt(item, by_ref):
    source=by_ref.get(item["reference"])
    if not source or not 0<=item["start"]<item["end"]<=len(source["text"]):
        raise ValueError("Evidence offsets unavailable")
    quote=source["text"][item["start"]:item["end"]]
    if quote!=item["quote"] or item["exact_source_sha256"]!=source["exact_source_sha256"]:
        raise ValueError("Evidence quote mismatch")
    return dict(reference=item["reference"],title=source["title"],url=source["url"],quote=quote,
                start=item["start"],end=item["end"])

def compare_claim(snapshot,claim_id):
    """Only exact quotes and tentative comparison signals; no new trust or writes."""
    report=snapshot["draft"]["report"]
    all_claims=report["claims"]
    selected=next((x for x in all_claims if x["candidate"]["candidate_id"]==claim_id),None)
    if selected is None:
        return None
    sources={source["reference"]:source for source in snapshot["sources"]}
    origin=_excerpt(selected["candidate"],sources)
    origin_words,origin_numbers=_terms(origin["quote"]),_numbers(origin["quote"])
    best={}
    for row in all_claims:
        candidate=row["candidate"]
        if candidate["reference"]==origin["reference"]:
            continue
        quote=candidate["quote"]
        same=_norm(quote)==_norm(origin["quote"])
        other=_terms(quote)
        overlap=len(other&origin_words)
        similarity=overlap/max(len(other|origin_words),1)
        if not same and (overlap<3 or similarity<.34):
            continue
        rank=(same,similarity)
        if candidate["reference"] in best and best[candidate["reference"]][0]>=rank:
            continue
        excerpt=_excerpt(candidate,sources)
        different_numbers=bool(origin_numbers and _numbers(quote) and origin_numbers!=_numbers(quote))
        excerpt.update(signal="matching_wording" if same else "different_numbers_in_related_wording" if different_numbers else "related_wording",
                       relationship_verified=False)
        best[candidate["reference"]]=(rank,excerpt)
    nearby=[x[1] for x in sorted(best.values(),key=lambda item:item[0],reverse=True)[:6]]
    relations=[]
    for item in selected["evidence"][:12]:
        read=_excerpt(item,sources)
        read.update(proposed_relation=item["proposed_relation"],rationale=item["rationale"],review_status="unreviewed")
        relations.append(read)
    warnings=[]
    if any(x["signal"]=="matching_wording" for x in nearby):
        warnings.append("Matching wording may reflect reuse, not independent agreement.")
    if any(x["signal"]=="different_numbers_in_related_wording" for x in nearby):
        warnings.append("Numbers differ in related passages. Check units, dates, and context before calling it a contradiction.")
    if {x["proposed_relation"] for x in relations}>={"supports","contradicts"}:
        warnings.append("Recorded proposals include support and contradiction; neither has been verified.")
    if not nearby and not relations:
        warnings.append("No comparable excerpt was identified in the saved candidates. That is not proof of agreement or disagreement.")
    refs={origin["reference"],*(x["reference"] for x in nearby),*(x["reference"] for x in relations)}
    dependencies=[x for x in report["publisher_independence"]["pairs"] if x["status"]=="possible_dependency" and set(x["references"])<=refs][:20]
    return dict(status="unverified",report_sha256=report["report_sha256"],claim_id=claim_id,
                origin=origin,nearby=nearby,proposed_relations=relations,warnings=warnings,
                possible_dependencies=dependencies,independent_agreement_verified=False)
