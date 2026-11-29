"""Extract bounded, verbatim candidate statements, never verified facts."""
from hashlib import sha256
import re
from .source_credibility import assess_sources

# Conservative sentence boundaries, including Bengali danda and CJK punctuation.
_BOUNDARY = re.compile(r"(?<=[.!?।॥])\s+|(?<=[。！？])\s*|\n+")
MAX_PER_SOURCE = 12
MAX_TOTAL = 60

def extract_claim_candidates(sources: list[dict]) -> dict:
    reviews = assess_sources(sources)
    candidates, skipped = [], []
    for source, review in zip(sources, reviews):
        ref, text = source["reference"], source["text"]
        if review["normalized_text_integrity"] != "matches":
            skipped.append({"reference": ref, "reason": "integrity_not_matched"})
            continue
        exact_digest = sha256(text.encode("utf-8")).hexdigest()
        start, count = 0, 0
        spans = []
        for boundary in _BOUNDARY.finditer(text):
            spans.append((start, boundary.start()))
            start = boundary.end()
        spans.append((start, len(text)))
        for left, right in spans:
            if count >= MAX_PER_SOURCE or len(candidates) >= MAX_TOTAL:
                break
            raw = text[left:right]
            if not raw.strip():
                continue
            a = left + len(raw) - len(raw.lstrip())
            b = left + len(raw.rstrip())
            quote = text[a:b]
            if not 25 <= len(quote) <= 500 or quote.endswith(("?", "？")):
                continue
            key = sha256(f"{ref}:{exact_digest}:{a}:{b}".encode()).hexdigest()
            candidates.append({"candidate_id": key, "reference": ref,
                               "start": a, "end": b, "quote": quote,
                               "exact_source_sha256": exact_digest,
                               "status": "unreviewed", "trusted": False})
            count += 1
        if count == 0:
            skipped.append({"reference": ref, "reason": "no_candidate_in_scope"})
        if len(candidates) >= MAX_TOTAL:
            break
    return {"candidates": candidates, "skipped": skipped,
            "method": "heuristic_verbatim_sentence_selection",
            "verification": "not_assessed",
            "limitations": ["Candidates may be opinions, commands, or inaccurate statements.",
                            "Sentence segmentation is heuristic and may miss claims.",
                            "Offsets refer to exact retrieved text, not original HTML.",
                            "Candidate selection never establishes truth or author intent."]}
