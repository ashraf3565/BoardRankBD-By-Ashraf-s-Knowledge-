import sys
import unittest
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import check_bteb


class FakeResponse:
    def __init__(self, *, redirect=None):
        self.headers = {"Location": redirect} if redirect else {}
        self.is_redirect = redirect is not None


class FakeSession:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.requested_urls = []

    def get(self, url, **kwargs):
        self.requested_urls.append(url)
        return next(self.responses)


class CheckBtebTests(unittest.TestCase):
    def test_url_allowlist_rejects_lookalike_hosts(self):
        self.assertTrue(check_bteb.is_allowed_bteb_url("https://bteb.gov.bd/notice"))
        self.assertTrue(check_bteb.is_allowed_bteb_url("https://files.bteb.portal.gov.bd/result.pdf"))
        self.assertFalse(check_bteb.is_allowed_bteb_url("https://bteb.gov.bd.attacker.example/result.pdf"))
        self.assertFalse(check_bteb.is_allowed_bteb_url("https://notbteb.gov.bd/result.pdf"))

    def test_redirects_are_checked_before_following(self):
        session = FakeSession([FakeResponse(redirect="https://attacker.example/file.pdf")])

        with self.assertRaises(ValueError):
            check_bteb.get_bteb_response(session, "https://bteb.gov.bd/result.pdf")

        self.assertEqual(session.requested_urls, ["https://bteb.gov.bd/result.pdf"])

    def test_long_sanitized_names_keep_pdf_extension(self):
        filename = check_bteb.sanitize_filename("a" * 140 + ".pdf")

        self.assertEqual(len(filename), 120)
        self.assertTrue(filename.endswith(".pdf"))

    def test_same_basename_from_different_urls_gets_distinct_filenames(self):
        first = check_bteb.filename_for_url("https://bteb.gov.bd/a/result.pdf", "result.pdf")
        second = check_bteb.filename_for_url("https://bteb.gov.bd/b/result.pdf", "result.pdf")

        self.assertNotEqual(first, second)
        self.assertTrue(first.endswith(".pdf"))
        self.assertTrue(second.endswith(".pdf"))

    def test_optional_feed_urls_are_empty_when_unset(self):
        os.environ.pop("BOARD_FEED_URLS", None)
        config_path = Path(check_bteb.ROOT_DIR) / "config" / "board_feeds.json"
        if config_path.exists():
            self.skipTest("Repository feed config is present")
        self.assertEqual(check_bteb.load_feed_urls(), [])


if __name__ == "__main__":
    unittest.main()
