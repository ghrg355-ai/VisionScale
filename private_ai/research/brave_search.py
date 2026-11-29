"""Opt-in internet search adapter; credentials are supplied by the administrator."""
import json
import urllib.request
import urllib.parse
from .search_provider import SearchResult

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class BraveSearchProvider:
    def __init__(self, api_key: str):
        if not isinstance(api_key, str) or not api_key.strip() or any(c in api_key for c in "\r\n"):
            raise ValueError("Search API credential required")
        self._key = api_key.strip()

    def search(self, query: str, limit: int) -> list[SearchResult]:
        if not isinstance(query, str) or not query.strip() or len(query) > 4000:
            raise ValueError("Invalid query")
        if type(limit) is not int or not 1 <= limit <= 50:
            raise ValueError("Invalid limit")
        params = urllib.parse.urlencode({"q": query, "count": min(limit, 20)})
        request = urllib.request.Request(
            "https://api.search.brave.com/res/v1/web/search?" + params,
            headers={"Accept": "application/json", "X-Subscription-Token": self._key})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
        with opener.open(request, timeout=20) as response:
            raw = response.read(1048577)
        if len(raw) > 1048576:
            raise ValueError("Search response too large")
        payload = json.loads(raw)
        results = []
        for item in payload.get("web", {}).get("results", [])[:limit]:
            if isinstance(item, dict) and all(isinstance(item.get(k), str) for k in ("title", "url", "description")):
                results.append(SearchResult(item["title"], item["url"], item["description"]))
        return results
