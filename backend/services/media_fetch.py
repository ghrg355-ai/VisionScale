"""Direct authorized media URLs only; no redirects or platform bypass."""
import http.client
import ipaddress
import socket
import ssl
from urllib.parse import urlsplit
from backend.services.media_download_contract import validate_batch

MAX_BYTES = 64 * 1024 * 1024
ALLOWED = {"image/png", "image/jpeg", "image/webp", "video/mp4", "video/webm"}

def public_addresses(host):
    addresses = {entry[4][0] for entry in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)}
    if not addresses or any(not ipaddress.ip_address(a).is_global or ipaddress.ip_address(a).is_multicast for a in addresses):
        raise ValueError("Nonpublic destination")
    return sorted(addresses)

class PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self, host, address):
        super().__init__(host, 443, timeout=15, context=ssl.create_default_context())
        self.address = address
    def connect(self):
        raw = socket.create_connection((self.address, 443), self.timeout)
        try:
            self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
        except BaseException:
            raw.close()
            raise

def fetch_direct(url, output, *, authorized, max_bytes=MAX_BYTES):
    validate_batch({"urls": [url], "authorized": authorized})
    if type(max_bytes) is not int or not 1 <= max_bytes <= MAX_BYTES:
        raise ValueError("Invalid limit")
    p = urlsplit(url)
    host = p.hostname.encode("idna").decode("ascii")
    address = public_addresses(host)[0]
    conn = PinnedHTTPS(host, address)
    try:
        conn.request("GET", (p.path or "/") + ("?" + p.query if p.query else ""), headers={"Accept-Encoding": "identity"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("Only successful direct media responses supported")
        mime = response.getheader("Content-Type", "").split(";")[0].strip().lower()
        if mime not in ALLOWED or response.getheader("Content-Encoding", "identity").lower() != "identity":
            raise ValueError("Unsupported media response")
        length = response.getheader("Content-Length")
        if length is not None and not 0 < int(length) <= max_bytes:
            raise ValueError("Invalid media size")
        total = 0
        while True:
            chunk = response.read(65536)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise ValueError("Media exceeds limit")
            output.write(chunk)
        if not total or (length is not None and total != int(length)):
            raise ValueError("Incomplete media")
        return {"content_type": mime, "size": total}
    finally:
        conn.close()
# Caller must discard partial output on failure, validate actual media bytes,
# enforce job ownership, wall-clock deadlines and quotas before publication.
