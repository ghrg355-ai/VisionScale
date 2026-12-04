"""HTTPS-only research retrieval. Retrieved content is untrusted evidence."""
import http.client
import ipaddress
import socket
import ssl
import time
from urllib.parse import urlsplit, urljoin
from .html_extract import extract_html, PageEvidence

MAX_BYTES = 2_000_000
MAX_REDIRECTS = 3
TIMEOUT = 10.0
REDIRECTS = {301, 302, 303, 307, 308}

def _public_address(value):
    ip = ipaddress.ip_address(value)
    return (ip.is_global and not ip.is_multicast and not ip.is_reserved
            and not ip.is_loopback and not ip.is_link_local and not ip.is_unspecified
            and not (ip.version == 6 and (ip.is_site_local or ip.ipv4_mapped or ip.sixtofour or ip.teredo
                                          or ip in ipaddress.ip_network("64:ff9b::/96")
                                          or ip in ipaddress.ip_network("64:ff9b:1::/48"))))

def _target(url):
    if (not isinstance(url, str) or not 1 <= len(url) <= 2048
            or any(ord(c) <= 32 or ord(c) >= 127 or c == chr(92) for c in url)):
        raise ValueError("Invalid research URL")
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
            or parsed.password is not None or parsed.port not in (None, 443)
            or "%" in parsed.netloc):
        raise ValueError("Only public HTTPS URLs on port 443 are allowed")
    host = parsed.hostname
    if host.endswith(".") or not host or parsed.fragment:
        raise ValueError("Invalid host or fragment")
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query
    return host, path

def _resolve(host):
    records = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM, proto=socket.IPPROTO_TCP)
    if not records or len(records) > 32:
        raise ValueError("Invalid DNS response")
    addresses = []
    for family, _, _, _, sockaddr in records:
        if (family not in (socket.AF_INET, socket.AF_INET6)
                or not _public_address(sockaddr[0])):
            raise ValueError("Non-public destination rejected")
        if family == socket.AF_INET6 and sockaddr[3]:
            raise ValueError("Scoped IPv6 destination rejected")
        addresses.append((family, sockaddr))
    return addresses[0]

class _PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self, host, address, timeout):
        super().__init__(host, port=443, timeout=timeout, context=ssl.create_default_context())
        self.address = address

    def connect(self):
        family, sockaddr = self.address
        raw = socket.socket(family, socket.SOCK_STREAM, socket.IPPROTO_TCP)
        try:
            raw.settimeout(self.timeout)
            raw.connect(sockaddr)
            # The original host, not the pinned IP, is used for TLS verification.
            self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
        except BaseException:
            raw.close()
            raise

def fetch_page(url: str, *, url_allowed=None) -> PageEvidence:
    """Fetch public HTML without proxy, cookies, credentials or script execution.

    Socket operations have an inactivity timeout; DNS and slow response headers
    are not guaranteed to obey a total wall-clock deadline. Run in a supervised
    worker with an external deadline and outbound network policy before deployment.
    """
    deadline = time.monotonic() + 30
    for hop in range(MAX_REDIRECTS + 1):
        if url_allowed is not None and not url_allowed(url):
            raise ValueError('Research source not approved')
        host, path = _target(url)
        address = _resolve(host)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Research retrieval deadline exceeded")
        conn = _PinnedHTTPS(host, address, min(TIMEOUT, remaining))
        try:
            conn.request("GET", path, headers={"Accept": "text/html, application/xhtml+xml",
                         "Accept-Encoding": "identity", "User-Agent": "VisionScaleResearch/1.0",
                         "Connection": "close"})
            with conn.getresponse() as response:
                if response.status in REDIRECTS:
                    location = response.getheader("Location")
                    if (not location or hop == MAX_REDIRECTS or len(location) > 2048
                            or any(ord(c) <= 32 or ord(c) >= 127 or c == chr(92) for c in location)):
                        raise ValueError("Redirect rejected")
                    url = urljoin(url, location)
                    continue
                if response.status != 200:
                    raise ValueError("Research source returned an unsuccessful status")
                if response.headers.get_content_type() not in ("text/html", "application/xhtml+xml"):
                    raise ValueError("Research source is not HTML")
                if response.getheader("Content-Encoding", "identity").strip().lower() != "identity":
                    raise ValueError("Encoded responses are not accepted")
                lengths = response.headers.get_all("Content-Length", [])
                if lengths and (len(lengths) != 1 or not lengths[0].isdigit()
                                or int(lengths[0]) > MAX_BYTES):
                    raise ValueError("Research response too large or invalid")
                body = bytearray()
                while True:
                    if time.monotonic() >= deadline:
                        raise TimeoutError("Research retrieval deadline exceeded")
                    chunk = response.read1(min(65536, MAX_BYTES + 1 - len(body)))
                    if not chunk:
                        break
                    body.extend(chunk)
                    if len(body) > MAX_BYTES:
                        raise ValueError("Research response too large")
                return extract_html(url, bytes(body))
        finally:
            conn.close()
    raise ValueError("Redirect limit exceeded")
