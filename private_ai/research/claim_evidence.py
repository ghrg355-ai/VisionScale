"""Validate proposed evidence assessments; semantic judgments remain unreviewed."""
from hashlib import sha256
from .claim_extract import extract_claim_candidates
from .source_credibility import assess_sources

RELATIONS = frozenset({"supports", "contradicts", "inconclusive"})
MAX_ASSESSMENTS = 120

def assess_claim_evidence(sources: list[dict], proposals: list[dict]) -> dict:
    """Bind an externally proposed relation to intact source text.

    Neither model-generated nor human-supplied proposals confer verified status.
    Authentication and reviewer authorization belong to the calling service.
    """
    reviews = assess_sources(sources)
    extracted = extract_claim_candidates(sources)
    claims = {c["candidate_id"]: c for c in extracted["candidates"]}
    by_ref = {s["reference"]: s for s, r in zip(sources, reviews)
              if r["normalized_text_integrity"] == "matches"}
    if not isinstance(proposals, list) or len(proposals) > MAX_ASSESSMENTS:
        raise ValueError("Invalid assessment collection")
    assessments, seen = [], set()
    for proposal in proposals:
        if not isinstance(proposal, dict):
            raise ValueError("Invalid assessment")
        claim_id = proposal.get("candidate_id")
        ref, start, end = (proposal.get(k) for k in ("reference", "start", "end"))
        relation, rationale = proposal.get("relation"), proposal.get("rationale")
        if (not isinstance(claim_id, str) or claim_id not in claims
                or type(ref) is not int or ref not in by_ref
                or type(start) is not int or type(end) is not int
                or not isinstance(relation, str) or relation not in RELATIONS
                or not isinstance(rationale, str) or not rationale.strip()
                or len(rationale) > 2000):
            raise ValueError("Invalid claim evidence proposal")
        source = by_ref[ref]
        body = source["text"]
        if not 0 <= start < end <= len(body) or end - start > 2000:
            raise ValueError("Invalid evidence span")
        quote = body[start:end]
        if not quote.strip():
            raise ValueError("Empty evidence span")
        digest = sha256(body.encode("utf-8")).hexdigest()
        if proposal.get("exact_source_sha256") != digest:
            raise ValueError("Evidence digest mismatch")
        key = (claim_id, ref, start, end)
        if key in seen:
            raise ValueError("Duplicate or conflicting span assessment")
        seen.add(key)
        origin = claims[claim_id]["reference"] == ref
        assessments.append({"candidate_id": claim_id, "reference": ref,
                            "start": start, "end": end, "quote": quote,
                            "exact_source_sha256": digest,
                            "proposed_relation": relation, "rationale": rationale.strip(),
                            "origin_source": origin, "independence": "unknown",
                            "review_status": "unreviewed", "trusted": False})
    summaries = []
    for claim_id in claims:
        rows = [a for a in assessments if a["candidate_id"] == claim_id]
        summaries.append({"candidate_id": claim_id,
                          "proposed_counts": {r: sum(a["proposed_relation"] == r for a in rows)
                                              for r in sorted(RELATIONS)},
                          "cross_source_references": sorted({a["reference"] for a in rows
                                                             if not a["origin_source"]}),
                          "verification": "not_assessed"})
    return {"assessments": assessments, "claims": summaries,
            "status": "draft", "verification": "not_assessed",
            "limitations": ["Relations are proposals, not independently verified judgments.",
                            "Cross-source references do not establish publisher independence.",
                            "Original-source excerpts are not independent corroboration."]}
