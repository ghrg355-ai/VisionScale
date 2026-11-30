"""Validate a reviewed knowledge record against its verified draft snapshot."""
import hashlib
import json
import unicodedata

def validate_reviewed_entry(snapshot, *, candidate_id, report_sha256, content, content_sha256, citations_json):
    if not snapshot:
        raise ValueError("Missing reviewed knowledge evidence")
    report=snapshot["draft"]["report"]
    if report["report_sha256"]!=report_sha256:
        raise ValueError("Reviewed knowledge report mismatch")
    candidate=next((item["candidate"] for item in report["claims"]
                    if item["candidate"]["candidate_id"]==candidate_id),None)
    if candidate is None:
        raise ValueError("Missing reviewed knowledge candidate")
    source=next((item for item in snapshot["sources"]
                 if item["reference"]==candidate["reference"]),None)
    if source is None or content!=candidate["quote"] or source["text"][candidate["start"]:candidate["end"]]!=content:
        raise ValueError("Reviewed knowledge source span mismatch")
    normalized=" ".join(unicodedata.normalize("NFKC",content).casefold().split())
    if hashlib.sha256(normalized.encode("utf-8")).hexdigest()!=content_sha256:
        raise ValueError("Reviewed knowledge content digest mismatch")
    expected=[{"reference":source["reference"],"url":source["url"],
               "exact_source_sha256":source["exact_source_sha256"]}]
    if json.loads(citations_json)!=expected:
        raise ValueError("Reviewed knowledge citation mismatch")
    return expected
