"""Extract untrusted evidence from already retrieved HTML; never fetch URLs."""
from html.parser import HTMLParser
from dataclasses import dataclass

@dataclass(frozen=True)
class PageEvidence:
    source_url: str
    title: str
    text: str
    trusted: bool = False

class _Extractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hidden = []
        self.parts = []
        self.titles = []
        self.in_title = False
    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "template", "noscript", "iframe", "svg"}:
            self.hidden.append(tag)
        if tag == "title" and not self.hidden:
            self.in_title = True
    def handle_endtag(self, tag):
        if self.hidden and self.hidden[-1] == tag:
            self.hidden.pop()
        if tag == "title":
            self.in_title = False
    def handle_data(self, data):
        if not self.hidden:
            (self.titles if self.in_title else self.parts).append(data)

def extract_html(source_url: str, html: bytes) -> PageEvidence:
    if not isinstance(html, bytes) or len(html) > 2_000_000:
        raise ValueError("Invalid HTML size")
    parser = _Extractor()
    parser.feed(html.decode("utf-8", errors="replace"))
    parser.close()
    return PageEvidence(source_url, " ".join(" ".join(parser.titles).split())[:300],
                        " ".join(" ".join(parser.parts).split())[:50000])
