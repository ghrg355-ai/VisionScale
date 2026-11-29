"""Source credibility review: evidence integrity is not factual verification."""
from datetime import datetime
from hashlib import sha256
from urllib.parse import urlsplit
import hmac

KINDS = frozenset({"primary", "secondary", "tertiary", "unknown"})

def assess_source(source: dict) -> dict:
    """Check provenance fields and normalized text integrity, without trusting claims."""
    if not isinstance(source, dict) or source.get("trusted") is not False:
        raise ValueError("Expected untrusted research evidence")
    ref, url, text = (source.get(k) for k in ("reference", "url", "text"))
    if (type(ref) is not int or ref < 1 or not isinstance(url, str)
            or not 1 <= len(url) <= 2048 or not isinstance(text, str)
            or not text.strip() or len(text) > 50000):
        raise ValueError("Invalid evidence fields")
    if any(ord(c) <= 32 or ord(c) >= 127 or c == chr(92) for c in url):
        raise ValueError("Invalid source URL")
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or parsed.port not in (None, 443)):
        raise ValueError("Invalid source URL")
    digest = sha256(" ".join(text.split()).encode("utf-8")).hexdigest()
    expected = source.get("normalized_text_sha256")
    integrity = "missing"
    if expected is not None:
        integrity = ("matches" if isinstance(expected, str) and len(expected) == 64
                     and expected.isascii() and hmac.compare_digest(expected, digest)
                     else "mismatch")
    timestamp = source.get("retrieved_at")
    timestamp_status = "missing"
    if timestamp is not None:
        timestamp_status = "invalid"
        if isinstance(timestamp, str) and len(timestamp) <= 64:
            try:
                dt = datetime.fromisoformat(timestamp)
                if dt.tzinfo is not None and dt.utcoffset() is not None:
                    timestamp_status = "recorded"
            except (ValueError, OverflowError):
                pass
    return {"reference": ref, "hostname": parsed.hostname.lower(),
            "normalized_text_integrity": integrity,
            "retrieval_timestamp": timestamp_status,
            "publisher_identity": "unverified", "source_kind": "unknown",
            "editorial_process": "unknown", "independence": "unknown",
            "claim_verification": "not_assessed", "trusted": False,
            "review_required": True,
            "limitations": ["Matching hashes establish consistency with the supplied digest only.",
                            "Retrieval time is not publication time.",
                            "HTTPS and hostnames do not establish publisher credibility."]}

def assess_sources(sources: list[dict]) -> list[dict]:
    if not isinstance(sources, list) or len(sources) > 10:
        raise ValueError("Expected at most ten sources")
    results = [assess_source(source) for source in sources]
    if len({r["reference"] for r in results}) != len(results):
        raise ValueError("Duplicate source reference")
    return results
