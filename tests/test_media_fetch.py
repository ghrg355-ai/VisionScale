import io
import unittest
from unittest.mock import patch, MagicMock
from backend.services.media_fetch import fetch_direct, public_addresses

class MediaFetchTests(unittest.TestCase):
    @patch("backend.services.media_fetch.socket.getaddrinfo")
    def test_dns_rejects_mixed_private_addresses(self, dns):
        dns.return_value = [(None,None,None,None,("8.8.8.8",443)), (None,None,None,None,("127.0.0.1",443))]
        with self.assertRaises(ValueError):
            public_addresses("example.com")

    @patch("backend.services.media_fetch.PinnedHTTPS")
    @patch("backend.services.media_fetch.public_addresses", return_value=["8.8.8.8"])
    def test_response_limits(self, dns, connection):
        conn = connection.return_value
        for status, mime, length, chunks, limit, accepted in [
            (200,"image/png","3",[b"abc",b""],3,True),
            (302,"image/png","3",[b"abc",b""],3,False),
            (200,"text/html","3",[b"abc",b""],3,False),
            (200,"image/png",None,[b"abcd",b""],3,False),
            (200,"image/png","3",[b"a",b""],3,False),
        ]:
            with self.subTest(status=status,mime=mime,length=length,chunks=chunks):
                response = MagicMock()
                response.status = status
                headers = {"Content-Type":mime,"Content-Length":length}
                response.getheader.side_effect = lambda key, default=None: headers.get(key,default)
                response.read.side_effect = chunks
                conn.getresponse.return_value = response
                out = io.BytesIO()
                if accepted:
                    self.assertEqual(fetch_direct("https://example.com/a",out,authorized=True,max_bytes=limit)["size"],3)
                    self.assertEqual(out.getvalue(),b"abc")
                else:
                    with self.assertRaises(ValueError):
                        fetch_direct("https://example.com/a",out,authorized=True,max_bytes=limit)
                conn.close.assert_called()

    @patch("backend.services.media_fetch.public_addresses")
    def test_permission_required_before_network(self, dns):
        with self.assertRaises(ValueError):
            fetch_direct("https://example.com/a",io.BytesIO(),authorized=False)
        dns.assert_not_called()
