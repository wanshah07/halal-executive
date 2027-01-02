"""The correction touches only the listed row, only while it still quotes an address, and keeps every other column."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("HE_API_URL", "http://x")
import faq_wording as fw  # noqa: E402


class FaqWordingTest(unittest.TestCase):
    def test_only_the_listed_row_and_only_once(self):
        row = {"id": "FAQ-0259", "status": "published", "source_refs": "a;b", "approved_at": "", "answer_formal_en": "Send it to someone@example.com."}
        other = {"id": "FAQ-0001", "answer_formal_en": "Write to office@example.com."}
        up = fw.corrected([other, row], "2027-01-01T00:00:00+00:00")
        self.assertEqual([r["id"] for r in up], ["FAQ-0259"])
        self.assertEqual((up[0]["status"], up[0]["source_refs"]), ("published", "a;b"))
        self.assertEqual(fw.corrected(up, "later"), [])

    def test_the_new_wording_quotes_no_address(self):
        for fields in fw.WORDING.values():
            for text in fields.values():
                self.assertNotRegex(text, fw.ADDRESS)


if __name__ == "__main__":
    unittest.main()
