"""Identify possible source dependencies without asserting independent ownership."""
from .evidence_compare import compare_evidence
from .source_credibility import assess_sources

def assess_independence(sources: list[dict]) -> dict:
    reviews = assess_sources(sources)
    comparison = compare_evidence(sources)
    pairs = []
    for pair in comparison["comparisons"]:
        reasons = []
        if pair["same_hostname"]:
            reasons.append("same_hostname")
        if pair["possible_republication"]:
            reasons.append("possible_republication")
        pairs.append({"references": pair["references"],
                      "status": "possible_dependency" if reasons else "unknown",
                      "reasons": reasons, "independently_confirmed": False})
    return {"pairs": pairs,
            "source_count": len(reviews),
            "confirmed_independent_pairs": 0,
            "status": "unverified",
            "limitations": ["Different hostnames do not prove separate ownership.",
                            "Low textual overlap does not prove independent reporting.",
                            "Publisher ownership and original reporting require external review."]}
