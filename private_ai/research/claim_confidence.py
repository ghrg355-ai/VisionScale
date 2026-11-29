"""Conservative claim-level uncertainty assessment from revalidated evidence."""
from .claim_extract import extract_claim_candidates
from .claim_evidence import assess_claim_evidence
from .publisher_independence import assess_independence

def assess_confidence(sources: list[dict], proposals: list[dict]) -> dict:
    """Recompute from source text and proposals; never trust caller-supplied counts."""
    evidence = assess_claim_evidence(sources, proposals)
    claims = extract_claim_candidates(sources)["candidates"]
    independence = assess_independence(sources)
    dependencies = {frozenset(pair["references"]) for pair in independence["pairs"]
                    if pair["status"] == "possible_dependency"}
    results = []
    for claim in claims:
        claim_id, origin = claim["candidate_id"], claim["reference"]
        rows = [row for row in evidence["assessments"] if row["candidate_id"] == claim_id]
        refs = {relation: {row["reference"] for row in rows
                           if row["proposed_relation"] == relation}
                for relation in ("supports", "contradicts", "inconclusive")}
        external_support = refs["supports"] - {origin}
        external_contradiction = refs["contradicts"] - {origin}
        relevant = refs["supports"] | refs["contradicts"] | {origin}
        flags = []
        if any(pair <= relevant for pair in dependencies):
            flags.append("possible_source_dependency")
        if refs["supports"] & refs["contradicts"]:
            flags.append("conflicting_proposals_within_source")
        if not rows:
            status = "no_assessment"
        elif refs["supports"] and refs["contradicts"]:
            status = "conflicting_proposals"
        elif refs["contradicts"]:
            status = "proposed_contradiction"
        elif external_support:
            status = "proposed_cross_source_support"
        elif refs["supports"]:
            status = "origin_only_support"
        else:
            status = "inconclusive"
        results.append({"candidate_id": claim_id, "status": status,
                        "support_references": sorted(refs["supports"]),
                        "contradiction_references": sorted(refs["contradicts"]),
                        "inconclusive_references": sorted(refs["inconclusive"]),
                        "external_support_references": sorted(external_support),
                        "external_contradiction_references": sorted(external_contradiction),
                        "confirmed_independent_support_count": 0,
                        "uncertainty_flags": flags,
                        "confidence": "undetermined", "verification": "unverified",
                        "review_required": True, "eligible_for_knowledge_promotion": False})
    return {"claims": results, "status": "draft",
            "verification": "unverified",
            "limitations": ["Evidence relations are unreviewed proposals.",
                            "Reference counts are not independent corroboration.",
                            "No numeric probability of truth is inferred."]}
