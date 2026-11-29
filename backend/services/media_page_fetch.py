"""Authorized static HTML retrieval; no redirects, cookies or script execution."""
import time
from urllib.parse import urlsplit
from backend.services.media_download_contract import validate_batch
from backend.services.media_fetch import PinnedHTTPS, public_addresses
from backend.services.media_page_extraction import MAX_HTML, extract_candidates

def discover_media(url, *, authorized):
    validate_batch({"urls": [url], "authorized": authorized})
    deadline = time.monotonic() + 30
    p = urlsplit(url)
    host = p.hostname.encode("idna").decode("ascii")
    address = public_addresses(host)[0]
    conn = PinnedHTTPS(host, address)
    try:
        conn.request("GET", (p.path or "/") + ("?" + p.query if p.query else ""),
                     headers={"Accept": "text/html", "Accept-Encoding": "identity"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("Unsupported HTTP status")
        if response.getheader("Content-Type", "").split(";")[0].strip().lower() != "text/html":
            raise ValueError("Expected HTML")
        if response.getheader("Content-Encoding", "identity").lower() != "identity":
            raise ValueError("Unsupported encoding")
        length = response.getheader("Content-Length")
        if length is not None and not 0 <= int(length) <= MAX_HTML:
            raise ValueError("HTML exceeds limit")
        body = bytearray()
        while True:
            if time.monotonic() >= deadline:
                raise ValueError("HTML retrieval deadline exceeded")
            chunk = response.read1(min(65536, MAX_HTML + 1 - len(body)))
            if not chunk:
                break
            body.extend(chunk)
            if len(body) > MAX_HTML:
                raise ValueError("HTML exceeds limit")
        if length is not None and len(body) != int(length):
            raise ValueError("Incomplete HTML")
        return extract_candidates(bytes(body), url, authorized=authorized)
    finally:
        conn.close()
# Worker-level hard deadline and outbound network policy are still required.
# Every extracted candidate must be independently authorized and checked at fetch time.
