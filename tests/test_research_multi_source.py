"""Research orchestration tests with fake search and retrieval; no live network."""
import pytest
from private_ai.research.multi_source import collect_research
from private_ai.research.search_provider import SearchResult
from private_ai.research.html_extract import PageEvidence

class Provider:
    def __init__(self, groups):
        self.groups = groups
        self.calls = []
    def search(self, query, limit):
        self.calls.append((query, limit))
        group = self.groups[query]
        if isinstance(group, Exception):
            raise group
        return [SearchResult(url, url, "") for url in group[:limit]]

A, B, C, D = ("https://example.com/" + c for c in "abcd")

def page(url):
    return PageEvidence(url, "Title", "Evidence " + url)

def test_query_interleaving_and_provenance():
    provider = Provider({"main":[A,B,C], "alternate":[D,A]})
    report = collect_research("main", provider, fetcher=page, limit=3,
                              queries=("alternate", " main "))
    assert report["queries"] == ["main", "alternate"]
    assert [s["url"] for s in report["sources"]] == [A,D,B]
    assert report["sources"][0]["discovered_by"] == ["main","alternate"]
    assert report["candidate_count"] == 3
    assert all(s["verification"] == "unverified" and not s["trusted"] for s in report["sources"])

def test_duplicate_content_and_redirect_url():
    provider = Provider({"main":[A,B,C]})
    pages = {A:PageEvidence(A,"A","same text"), B:PageEvidence(B,"B","same  text"),
             C:PageEvidence(A,"C","different")}
    report = collect_research("main", provider, fetcher=pages.__getitem__)
    assert len(report["sources"]) == 1
    assert len(report["duplicates"]) == 2

def test_partial_failure_without_exception_details():
    provider = Provider({"main":OSError("secret"), "alternate":[A,B]})
    def fetch(url):
        if url == A:
            raise TimeoutError("private details")
        return page(url)
    report = collect_research("main", provider, fetcher=fetch, queries=("alternate",))
    assert len(report["sources"]) == 1
    assert report["search_failures"] == [{"query":"main","reason":"search_failed"}]
    assert report["failures"] == [{"candidate_url":A,"reason":"retrieval_or_validation_failed"}]
    assert "secret" not in repr(report)
    assert "private details" not in repr(report)

@pytest.mark.parametrize("invalid", [None, "", " ", "x"*4001])
def test_invalid_query_rejected(invalid):
    provider = Provider({})
    with pytest.raises(ValueError):
        collect_research("main", provider, fetcher=page, queries=(invalid,))
    assert provider.calls == []

def test_bounds_before_search():
    provider = Provider({})
    with pytest.raises(ValueError):
        collect_research("main", provider, fetcher=page, limit=11)
    with pytest.raises(ValueError):
        collect_research("main", provider, fetcher=page, queries=("a","b","c","d","e"))
    assert provider.calls == []

def test_reject_trusted_or_invalid_evidence():
    provider = Provider({"main":[A,B]})
    pages = {A:PageEvidence(A,"A","text",True),B:PageEvidence(None,"B","text")}
    report = collect_research("main", provider, fetcher=pages.__getitem__)
    assert report["sources"] == []
    assert len(report["failures"]) == 2


def test_malformed_provider_candidates_filtered():
    class MalformedProvider:
        def search(self, query, limit):
            return [SearchResult(None,A,""), SearchResult("title",None,""),
                    SearchResult("title","https://@example.com/",""),
                    SearchResult("title","https://example.com:8443/",""),
                    SearchResult("title","https://example.com/a#fragment",""),
                    SearchResult("title",B,"")]
    report = collect_research("main", MalformedProvider(), fetcher=page, limit=6)
    assert [s["url"] for s in report["sources"]] == [B]


def test_invalid_final_url_isolated():
    provider = Provider({"main":[A,B]})
    def fetch(url):
        return PageEvidence("https://example.com/a\n", "Title", "Invalid source") if url == A else page(url)
    report = collect_research("main", provider, fetcher=fetch)
    assert [s["url"] for s in report["sources"]] == [B]
    assert len(report["failures"]) == 1


def test_http_protocol_failure_isolated():
    from http.client import BadStatusLine, IncompleteRead
    provider = Provider({"main":BadStatusLine("private details"), "alternate":[A,B]})
    def fetch(url):
        if url == A:
            raise IncompleteRead(b"private details")
        return page(url)
    report = collect_research("main", provider, fetcher=fetch, queries=("alternate",))
    assert [s["url"] for s in report["sources"]] == [B]
    assert len(report["failures"]) == len(report["search_failures"]) == 1
    assert "private details" not in repr(report)
