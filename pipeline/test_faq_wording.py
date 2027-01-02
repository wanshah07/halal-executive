"""The correction touches only the listed row, only while it still quotes an address outside gov.my, and keeps every other column."""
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

    def test_an_official_address_is_left_alone(self):
        row = {"id": "FAQ-0769", "answer_formal_en": "Write to office@islam.gov.my or office@example.com."}
        up = fw.corrected([row], "now")
        self.assertEqual(len(up), 1)
        self.assertEqual(fw.corrected(up, "later"), [])

    def test_the_new_wording_quotes_only_official_addresses(self):
        for fields in fw.WORDING.values():
            self.assertEqual(len(fields), 4)
            for text in fields.values():
                self.assertFalse(fw.unofficial(text))


if __name__ == "__main__":
    unittest.main()
