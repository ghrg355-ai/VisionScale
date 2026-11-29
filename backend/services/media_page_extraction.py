"""Extract candidates from already securely fetched HTML; never fetch here."""
from html.parser import HTMLParser
from urllib.parse import urljoin, urldefrag
from backend.services.media_download_contract import validate_batch

MAX_HTML = 2 * 1024 * 1024
MAX_CANDIDATES = 100

class MediaParser(HTMLParser):
    def __init__(self, page_url):
        super().__init__(convert_charrefs=True)
        self.page_url = page_url
        self.results = []
        self.seen = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "img":
            candidates = [(attrs.get("src"), "image")]
        elif tag == "video":
            candidates = [(attrs.get("src"), "video"), (attrs.get("poster"), "image")]
        elif tag == "source":
            mime = attrs.get("type") or ""
            candidates = [(attrs.get("src"), mime.split("/")[0])] if mime.startswith(("image/", "video/")) else []
        elif tag == "meta":
            kind = {"og:image":"image", "og:video":"video", "og:video:url":"video"}.get(attrs.get("property"))
            candidates = [(attrs.get("content"), kind)] if kind else []
        else:
            return
        for raw, kind in candidates:
            if not raw or len(self.results) >= MAX_CANDIDATES:
                continue
            try:
                url = urldefrag(urljoin(self.page_url, raw))[0]
                validate_batch({"urls":[url], "authorized":True})
            except ValueError:
                continue
            if url not in self.seen:
                self.seen.add(url)
                self.results.append({"url":url, "kind":kind})

def extract_candidates(html, page_url, *, authorized):
    validate_batch({"urls":[page_url], "authorized":authorized})
    if not isinstance(html, bytes) or len(html) > MAX_HTML:
        raise ValueError("Invalid HTML size")
    parser = MediaParser(page_url)
    parser.feed(html.decode("utf-8", errors="replace"))
    parser.close()
    return parser.results
