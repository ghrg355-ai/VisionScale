"""Request validation only; fetching requires a separately secured adapter."""
from urllib.parse import urlsplit
from ipaddress import ip_address

MAX_BATCH = 10
MAX_URL_LENGTH = 4096

def validate_batch(payload):
    if not isinstance(payload, dict) or set(payload) != {"urls", "authorized"}:
        raise ValueError("Invalid request")
    if payload["authorized"] is not True:
        raise ValueError("Permission confirmation required")
    urls = payload["urls"]
    if not isinstance(urls, list) or not 1 <= len(urls) <= MAX_BATCH:
        raise ValueError("Invalid batch size")
    result = []
    for url in urls:
        if not isinstance(url, str) or not 1 <= len(url) <= MAX_URL_LENGTH:
            raise ValueError("Invalid URL")
        if any(ord(c) <= 32 or ord(c) == 127 for c in url) or "\\" in url:
            raise ValueError("Invalid URL characters")
        p = urlsplit(url)
        if p.scheme != "https" or not p.hostname or p.username is not None or p.password is not None or p.port not in (None, 443):
            raise ValueError("HTTPS media URL required")
        host = p.hostname.rstrip(".").lower()
        if "." not in host or host.endswith((".local", ".localhost", ".internal")):
            raise ValueError("Public host required")
        try:
            ip_address(host)
        except ValueError:
            pass
        else:
            raise ValueError("IP literals not supported")
        result.append({"url": url, "delivery": "individual_file"})
    return result

# This is not an SSRF defense by itself. Network adapters must enforce
# public DNS/IP checks, pinned connections and redirect validation.
