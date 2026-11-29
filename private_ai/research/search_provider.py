"""Provider-neutral search boundary. No network access or execution at import."""
from dataclasses import dataclass
from typing import Protocol
from urllib.parse import urlsplit

@dataclass(frozen=True)
class SearchResult:
    title: str
    url: str
    excerpt: str

class SearchProvider(Protocol):
    def search(self, query: str, limit: int) -> list[SearchResult]: ...

def collect_candidates(provider: SearchProvider, query: str, limit: int = 10) -> list[SearchResult]:
    """Return unverified candidates; URLs are references, never fetched here."""
    if not isinstance(query, str) or not query.strip() or len(query) > 4000:
        raise ValueError("Invalid search query")
    if type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError("Invalid search limit")
    results = provider.search(query.strip(), limit)
    if not isinstance(results, list) or len(results) > limit:
        raise ValueError("Invalid provider response")
    candidates = []
    seen = set()
    for result in results:
        if not isinstance(result, SearchResult):
            continue
        try:
            url = urlsplit(result.url)
            if url.scheme != "https" or not url.hostname or url.username or url.password:
                continue
        except ValueError:
            continue
        if result.url in seen or len(result.url) > 2048:
            continue
        seen.add(result.url)
        candidates.append(SearchResult(result.title[:300], result.url, result.excerpt[:4000]))
    return candidates
