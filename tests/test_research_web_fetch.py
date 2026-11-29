"""Offline research retrieval regressions. No external network requests."""
import io
import socket
from email.message import Message
from unittest.mock import patch
import pytest
from private_ai.research import web_fetch as w

@pytest.mark.parametrize("url", ["http://example.com", "https://user:pass@example.com",
    "https://example.com:8443", "https://example.com/#fragment",
    "https://example.com\\@localhost", "https://example.com/\n"])
def test_invalid_url(url):
    with pytest.raises(ValueError):
        w._target(url)

@pytest.mark.parametrize("ip", ["127.0.0.1", "10.0.0.1", "169.254.169.254",
    "100.64.0.1", "192.168.1.1", "::1", "::ffff:127.0.0.1", "fc00::1",
    "fe80::1", "fec0::1", "224.0.0.1", "ff02::1", "64:ff9b::a00:1"])
def test_nonpublic_ip(ip):
    assert not w._public_address(ip)

def test_mixed_dns_rejected():
    records = [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", (ip,443))
               for ip in ("93.184.216.34", "127.0.0.1")]
    with patch.object(w.socket, "getaddrinfo", return_value=records):
        with pytest.raises(ValueError):
            w._resolve("example.com")

class Response(io.BytesIO):
    def __init__(self, status=200, body=b"<title>Example</title><script>hidden</script><p>Evidence</p>", **headers):
        super().__init__(body)
        self.status = status
        self.headers = Message()
        self.headers["Content-Type"] = headers.pop("content_type", "text/html")
        for key, value in headers.items():
            self.headers[key.replace("_", "-")] = value
    def getheader(self, name, default=None):
        return self.headers.get(name, default)

PUBLIC = (socket.AF_INET, ("93.184.216.34",443))

def test_html_is_untrusted():
    with patch.object(w, "_resolve", return_value=PUBLIC), patch.object(w, "_PinnedHTTPS") as connection:
        connection.return_value.getresponse.return_value = Response()
        result = w.fetch_page("https://example.com/path")
        assert (result.title, result.text, result.trusted) == ("Example", "Evidence", False)
        connection.assert_called_once()
        assert connection.call_args.args[1] == PUBLIC
        connection.return_value.close.assert_called_once()

def test_redirect_revalidated():
    with patch.object(w, "_resolve", side_effect=[PUBLIC, ValueError("private")]) as resolve, patch.object(w, "_PinnedHTTPS") as connection:
        connection.return_value.getresponse.return_value = Response(302, location="https://localhost/")
        with pytest.raises(ValueError, match="private"):
            w.fetch_page("https://example.com/")
        assert resolve.call_count == 2
        assert connection.call_count == 1

def test_malformed_redirect_rejected():
    with patch.object(w, "_resolve", return_value=PUBLIC) as resolve, patch.object(w, "_PinnedHTTPS") as connection:
        connection.return_value.getresponse.return_value = Response(302, location="/a\\b")
        with pytest.raises(ValueError, match="Redirect"):
            w.fetch_page("https://example.com/")
        assert resolve.call_count == 1

@pytest.mark.parametrize("kwargs", [
    {"content_type":"application/octet-stream"},
    {"content_encoding":"gzip"},
    {"content_length":"2000001"},
    {"body":b"x" * 2000001},
])
def test_reject_unsupported_response(kwargs):
    with patch.object(w, "_resolve", return_value=PUBLIC), patch.object(w, "_PinnedHTTPS") as connection:
        connection.return_value.getresponse.return_value = Response(**kwargs)
        with pytest.raises(ValueError):
            w.fetch_page("https://example.com/")
        connection.return_value.close.assert_called_once()

def test_tls_uses_original_hostname_and_pinned_address():
    with patch.object(w.socket, "socket") as factory, patch.object(w.ssl, "create_default_context") as tls:
        conn = w._PinnedHTTPS("example.com", PUBLIC, 5)
        conn.connect()
        factory.return_value.connect.assert_called_once_with(PUBLIC[1])
        tls.return_value.wrap_socket.assert_called_once_with(factory.return_value, server_hostname="example.com")
