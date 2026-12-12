"""One event, one row: the day is read in Malaysia time and a reworded poster is the same event."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("HE_API_URL", "http://x")
import process_raw as pr  # noqa: E402


def ev(i, title, day, **kw):
    return dict({"id": i, "title": title, "date_start": day, "status": "published"}, **kw)


class EventsOneRowTest(unittest.TestCase):
    def test_day_is_malaysian(self):
        self.assertEqual(pr.event_day("2026-12-13T16:00:00.000Z"), "2026-12-14")
        self.assertEqual(pr.event_day("2027-01-12T09:00:00+08:00"), "2027-01-12")
        self.assertEqual(pr.event_day("2026-12-14"), "2026-12-14")
        self.assertEqual(pr.event_day(""), "")

    def test_reworded_poster_is_the_same_event(self):
        a = ev("EV-1", "Professional Halal Executive Training – December 2026 Intake (UNITI Halal Centre)", "2026-12-13T16:00:00.000Z")
        for t in ("Professional Halal Executive Course (Year End Promo)", "Professional Halal Executive Certificate Course (UNITI, HRD Corp Claimable)"):
            self.assertTrue(pr.same_event(a, ev("x", t, "2026-12-14")), t)

    def test_different_day_or_course_stays(self):
        a = ev("EV-1", "CHEP – Certified Halal Executive Programme (Year End Sale)", "2026-12-21")
        self.assertFalse(pr.same_event(a, ev("x", "CHAP – Certified Halal Internal Auditor Programme (Year End Sale)", "2026-12-21")))
        self.assertFalse(pr.same_event(a, ev("x", "CHEP – Certified Halal Executive Programme (Year End Sale)", "2027-02-01")))
        self.assertFalse(pr.same_event(ev("a", "Halal Training", "2026-12-21"), ev("b", "Halal Course Online", "2026-12-21")))

    def test_which_rows_are_hidden(self):
        rows = [ev("EV-0099", "Muzakarah Fiqh Halal 2027", "2027-01-12T09:00:00+08:00", link="https://x"),
                ev("EV-0128", "Muzakarah Fiqh Halal (UHAC, UNITI Halal Centre)", "2027-01-11T16:00:00.000Z"),
                ev("EV-M1", "Muzakarah Fiqh Halal", "2027-01-12"),                      # typed in Admin: never hidden
                ev("EV-0130", "Muzakarah Fiqh Halal 2027", "2027-01-12", status="hidden"),
                ev("EV-0131", "Food Labelling Training", "2026-12-19")]
        self.assertEqual([e["id"] for e in pr.duplicate_events(rows)], ["EV-0128"])


if __name__ == "__main__":
    unittest.main()
