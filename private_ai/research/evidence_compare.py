"""Descriptive research evidence signals, not truth or publisher trust scores."""
from itertools import combinations
from urllib.parse import urlsplit
import unicodedata
import re

def _shingles(text):
    words = re.findall(r"\w+", unicodedata.normalize("NFKC", text).casefold())
    if len(words) < 20:
        return set()
    return {tuple(words[i:i+5]) for i in range(len(words)-4)}

def compare_evidence(sources: list[dict]) -> dict:
    """Flag lexical overlap and same-host sources. Never infer claim agreement."""
    if not isinstance(sources, list) or len(sources) > 10:
        raise ValueError("Expected at most ten research sources")
    items = []
    seen = set()
    for source in sources:
        if not isinstance(source, dict) or source.get("trusted") is not False:
            raise ValueError("Expected untrusted research source")
        reference, url, text = (source.get(k) for k in ("reference", "url", "text"))
        if (type(reference) is not int or reference < 1 or reference in seen
                or not isinstance(url, str) or len(url) > 2048
                or not isinstance(text, str) or not text.strip() or len(text) > 50000):
            raise ValueError("Invalid research source")
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
                or parsed.password is not None or parsed.port not in (None, 443)):
            raise ValueError("Invalid source URL")
        seen.add(reference)
        host = parsed.hostname.lower().rstrip(".")
        items.append((reference, host, _shingles(text)))
    indicators = [{"reference": ref, "hostname": host,
                   "publisher_verified": False, "claims_verified": False,
                   "overlap_comparable": bool(shingles)}
                  for ref, host, shingles in items]
    comparisons = []
    for (a, host_a, sa), (b, host_b, sb) in combinations(items, 2):
        similarity = len(sa & sb) / len(sa | sb) if sa and sb else None
        comparisons.append({"references": [a, b], "same_hostname": host_a == host_b,
                            "lexical_overlap": round(similarity, 4) if similarity is not None else None,
                            "possible_republication": similarity is not None and similarity >= 0.8,
                            "independence": "unknown", "claim_agreement": "not_assessed"})
    return {"sources": indicators, "comparisons": comparisons,
            "distinct_hostnames": len({host for _, host, _ in items}),
            "verification": "unverified",
            "limitations": ["Hostnames do not establish independent ownership.",
                            "Lexical overlap is not semantic agreement or factual accuracy.",
                            "Low overlap cannot establish independent reporting."]}
