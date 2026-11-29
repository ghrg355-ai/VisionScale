import unittest
from backend.services.media_page_extraction import extract_candidates

class MediaPageExtractionTests(unittest.TestCase):
    def test_extract(self):
        html = b'<img src="/a.png"><img src="/a.png#duplicate"><video src="/v.mp4" poster="/p.jpg"><meta property="og:image" content="https://cdn.example.com/b.jpg"><img src="http://example.com/no"><img src="https://127.0.0.1/no"><script>var x = "<img src=/hidden>";</script>'
        result = extract_candidates(html, "https://example.com/page", authorized=True)
        self.assertEqual(result, [
            {"url":"https://example.com/a.png","kind":"image"},
            {"url":"https://example.com/v.mp4","kind":"video"},
            {"url":"https://example.com/p.jpg","kind":"image"},
            {"url":"https://cdn.example.com/b.jpg","kind":"image"},
        ])

    def test_limits(self):
        html = b"".join(f'<img src="/{i}.png">'.encode() for i in range(110))
        self.assertEqual(len(extract_candidates(html,"https://example.com",authorized=True)),100)
        with self.assertRaises(ValueError):
            extract_candidates(b"x" * (2*1024*1024+1),"https://example.com",authorized=True)
        with self.assertRaises(ValueError):
            extract_candidates(html,"https://example.com",authorized=False)

    def test_responsive_and_lazy(self):
        html = b'<picture><source srcset="/large.webp 1200w, /small.webp 400w"><img src="/small.webp" data-original="/original.png" data-srcset="/retina.png 2x, /bad.png invalid"></picture><source srcset="/outside.png 2x">'
        result = extract_candidates(html, "https://example.com/page", authorized=True)
        self.assertEqual([x["url"] for x in result], [
            "https://example.com/large.webp",
            "https://example.com/small.webp",
            "https://example.com/original.png",
            "https://example.com/retina.png",
        ])
