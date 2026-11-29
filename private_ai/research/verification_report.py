"""Build a review-only research report from validated evidence and proposals.

This module neither authenticates reviewers nor approves or installs knowledge.
"""
from collections import Counter
from hashlib import sha256
import json
from .claim_extract import extract_claim_candidates
from .claim_evidence import assess_claim_evidence
from .claim_confidence import assess_confidence
from .publisher_independence import assess_independence
from .source_credibility import assess_sources

def build_verification_report(question: str, sources: list[dict], proposals: list[dict]) -> dict:
    if not isinstance(question, str) or not question.strip() or len(question) > 4000:
        raise ValueError("Invalid research question")
    credibility = assess_sources(sources)
    extraction = extract_claim_candidates(sources)
    evidence = assess_claim_evidence(sources, proposals)
    confidence = assess_confidence(sources, proposals)
    independence = assess_independence(sources)
    references = []
    for source, review in zip(sources, credibility):
        title = source.get("title", "")
        if not isinstance(title, str) or len(title) > 300:
            raise ValueError("Invalid source title")
        references.append({"reference": source["reference"], "url": source["url"],
                           "title": title, "exact_source_sha256": sha256(
                               source["text"].encode("utf-8")).hexdigest(),
                           "credibility": review})
    by_claim = {c["candidate_id"]: c for c in confidence["claims"]}
    claims = []
    for claim in extraction["candidates"]:
        cid = claim["candidate_id"]
        claims.append({"candidate": claim, "assessment": by_claim[cid],
                       "evidence": [a for a in evidence["assessments"] if a["candidate_id"] == cid]})
    report = {"schema_version": 1, "question": question.strip(),
              "status": "awaiting_review", "verification": "unverified",
              "trusted": False, "approval_required": True,
              "eligible_for_knowledge_promotion": False,
              "eligible_for_skill_installation": False,
              "references": references, "claims": claims,
              "publisher_independence": independence,
              "skipped_sources": extraction["skipped"],
              "summary": {"source_count": len(references), "claim_count": len(claims),
                          "proposal_count": len(evidence["assessments"]),
                          "claim_status_counts": dict(Counter(c["assessment"]["status"] for c in claims)),
                          "verified_claim_count": 0},
              "limitations": ["Extracted candidates may be inaccurate, opinions or instructions.",
                              "Evidence relations are proposed, not verified.",
                              "Publisher independence remains unconfirmed.",
                              "An authenticated review service must authorize any subsequent promotion."]}
    canonical = json.dumps(report, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    report["report_sha256"] = sha256(canonical.encode("utf-8")).hexdigest()
    return report
