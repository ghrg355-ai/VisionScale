import unittest
from backend.services.media_download_contract import validate_batch, delivery_mode

class MediaDownloadContractTests(unittest.TestCase):
    def test_individual_delivery(self):
        urls = ["https://example.com/a.mp4", "https://example.com/b.png"]
        self.assertEqual(validate_batch({"urls": urls, "authorized": True}),
                         [{"url": u, "delivery": "individual_file"} for u in urls])

    def test_delivery_selection(self):
        self.assertEqual(delivery_mode(["a"]), "individual_file")
        self.assertEqual(delivery_mode(["a", "b"]), "zip")
        for ids in ([], ["a", "a"], ["a"] * 11, [None], [""]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                delivery_mode(ids)

    def test_invalid_requests(self):
        for payload in (
            {"urls": [], "authorized": True},
            {"urls": ["https://example.com/a"] * 11, "authorized": True},
            {"urls": ["https://example.com/a"], "authorized": False},
            {"urls": ["https://example.com/a"], "authorized": True, "zip": True},
            *({"urls": [u], "authorized": True} for u in (
                "http://example.com/a", "https://127.0.0.1/a",
                "https://user@example.com/a", "https://example.com:8080/a",
                "https://host.local/a", "https://example.com/a\n")),
        ):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                validate_batch(payload)

if __name__ == "__main__":
    unittest.main()
