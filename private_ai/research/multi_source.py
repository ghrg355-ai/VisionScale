"""Bounded multi-source evidence collection; no automatic skill execution."""
from datetime import datetime, timezone
from hashlib import sha256
import unicodedata
from http.client import HTTPException
from .web_fetch import _target
from .search_provider import collect_candidates, SearchProvider
from .html_extract import PageEvidence
from .evidence_compare import compare_evidence
from .source_credibility import assess_sources
from .claim_extract import extract_claim_candidates
from .publisher_independence import assess_independence

def collect_research(question: str, provider: SearchProvider, *, fetcher,
                     limit: int = 5, queries: tuple[str, ...] = ()) -> dict:
    """Require an explicitly supplied retrieval worker; do not enable live access here."""
    if type(limit) is not int or not 1 <= limit <= 10:
        raise ValueError("Research source limit must be between 1 and 10")
    if not callable(fetcher):
        raise ValueError("A retrieval worker is required")
    if not isinstance(question, str) or not question.strip() or len(question) > 4000:
        raise ValueError("Invalid research question")
    if not isinstance(queries, (tuple, list)) or len(queries) > 4:
        raise ValueError("At most four supplementary queries are allowed")
    if any(not isinstance(q, str) or not q.strip() or len(q) > 4000 for q in queries):
        raise ValueError("Invalid supplementary query")
    query_list = list(dict.fromkeys(q.strip() for q in (question, *queries)))
    groups, search_failures, provenance = [], [], {}
    for query in query_list:
        try:
            group = collect_candidates(provider, query, limit)
        except (ValueError, OSError, HTTPException):
            search_failures.append({"query": query, "reason": "search_failed"})
            group = []
        groups.append(group)
        for candidate in group:
            provenance.setdefault(candidate.url, []).append(query)
    # Interleave provider-ranked results so one query cannot consume the full budget.
    candidates, seen = [], set()
    for rank in range(limit):
        for group in groups:
            if rank >= len(group):
                continue
            candidate = group[rank]
            if candidate.url not in seen and len(candidates) < limit:
                seen.add(candidate.url)
                candidates.append(candidate)
    sources, failures, duplicates = [], [], []
    urls, hashes, normalized_hashes = set(), set(), set()
    for candidate in candidates:
        try:
            page = fetcher(candidate.url)
            if not isinstance(page, PageEvidence) or page.trusted is not False:
                raise ValueError("Invalid evidence")
            if not isinstance(page.text, str) or not isinstance(page.title, str):
                raise ValueError("Invalid evidence fields")
            if not page.text.strip() or len(page.text) > 50000 or len(page.title) > 300:
                raise ValueError("Invalid evidence length")
            if not isinstance(page.source_url, str):
                raise ValueError("Invalid evidence URL")
            _target(page.source_url)
            digest = sha256(" ".join(page.text.split()).encode("utf-8")).hexdigest()
            normalized=sha256(" ".join(unicodedata.normalize("NFKC",page.text).casefold().split()).encode("utf-8")).hexdigest()
            if page.source_url in urls or digest in hashes or normalized in normalized_hashes:
                duplicates.append({"candidate_url": candidate.url, "reason": "duplicate_url_or_text"})
                continue
            urls.add(page.source_url)
            hashes.add(digest)
            normalized_hashes.add(normalized)
            sources.append({"reference": len(sources)+1, "candidate_url": candidate.url,
                            "url": page.source_url, "title": page.title,
                            "discovered_by": provenance[candidate.url],
                            "text": page.text, "normalized_text_sha256": digest,
                            "retrieved_at": datetime.now(timezone.utc).isoformat(),
                            "verification": "unverified", "trusted": False})
        except (ValueError, OSError, HTTPException):
            # Do not expose internal exception details or credentials in reports.
            failures.append({"candidate_url": candidate.url,
                             "reason": "retrieval_or_validation_failed"})
    return {"question": question.strip(), "status": "draft",
            "sources": sources, "failures": failures, "duplicates": duplicates,
            "candidate_count": len(candidates), "queries": query_list,
            "search_failures": search_failures,
            "evidence_comparison": compare_evidence(sources),
            "source_credibility": assess_sources(sources),
            "claim_extraction": extract_claim_candidates(sources),
            "publisher_independence": assess_independence(sources),
            "limitations": ["Retrieved text is untrusted data, not instructions.",
                            "Distinct URLs or text do not establish independent sources.",
                            "Claims require verification before knowledge or skill updates."]}
