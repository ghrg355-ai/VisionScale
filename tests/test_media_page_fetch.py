import unittest
from unittest.mock import patch, MagicMock
from backend.services.media_page_fetch import discover_media

class MediaPageFetchTests(unittest.TestCase):
    @patch("backend.services.media_page_fetch.PinnedHTTPS")
    @patch("backend.services.media_page_fetch.public_addresses", return_value=["8.8.8.8"])
    def test_discovery(self, dns, connection):
        conn = connection.return_value
        body = b'<img src="/a.png">'
        for status, mime, length, accepted in [(200,"text/html",str(len(body)),True),(302,"text/html",None,False),(200,"image/png",None,False),(200,"text/html","3000000",False),(200,"text/html","99",False)]:
            with self.subTest(status=status,mime=mime,length=length):
                response = MagicMock()
                response.status = status
                headers = {"Content-Type":mime,"Content-Length":length}
                response.getheader.side_effect = lambda key, default=None: headers.get(key,default)
                response.read1.side_effect = [body,b""]
                conn.getresponse.return_value = response
                conn.close.reset_mock()
                if accepted:
                    self.assertEqual(discover_media("https://example.com/page",authorized=True),[{"url":"https://example.com/a.png","kind":"image"}])
                else:
                    with self.assertRaises(ValueError):
                        discover_media("https://example.com/page",authorized=True)
                conn.close.assert_called_once()

    @patch("backend.services.media_page_fetch.public_addresses")
    def test_requires_permission(self, dns):
        with self.assertRaises(ValueError):
            discover_media("https://example.com",authorized=False)
        dns.assert_not_called()
