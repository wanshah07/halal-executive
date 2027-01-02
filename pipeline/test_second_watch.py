import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("HE_API_URL", "http://x")
import second_watch as sw  # noqa: E402

NOW = dt.datetime(2026, 12, 12, 8, 0, tzinfo=dt.timezone.utc)
ago = lambda m: (NOW - dt.timedelta(minutes=m)).isoformat()  # noqa: E731


class SecondWatchTest(unittest.TestCase):
    def feed(self, **kw):
        f = {"collectors": {"whatsapp": {"ts": ago(3), "state": "CONNECTED", "state_since": ago(300)}, "telegram": {"ts": ago(4), "state": "CONNECTED"}},
             "runs": [{"ts": ago(12), "ok": True}] * 6}
        f.update(kw)
        return f

    def test_healthy(self):
        self.assertEqual(sw.problems(self.feed(), NOW), [])

    def test_silent_collector_and_logged_out(self):
        f = self.feed(collectors={"whatsapp": {"ts": ago(400), "state": "CONNECTED"}, "telegram": {"ts": ago(2), "state": "QR", "state_since": ago(200)}})
        p = sw.problems(f, NOW)
        self.assertEqual(len(p), 2)
        self.assertIn("whatsapp: no check-in for 400 minutes", p[1])
        self.assertIn("telegram: state QR", p[0])

    def test_just_restarted_is_not_a_problem(self):
        f = self.feed(collectors={"whatsapp": {"ts": ago(1), "state": "STARTING", "state_since": ago(5)}})
        self.assertEqual(sw.problems(f, NOW), [])

    def test_unlinked_whatsapp_is_told_at_once_and_a_silent_one_after_three_days(self):
        wa = {"ts": ago(1), "state": "QR", "state_since": ago(1), "last_msg": ago(13000)}
        for state in ("QR", "STARTING"):   # it restarts itself while it waits
            self.assertIn("not connected", sw.problems(self.feed(collectors={"whatsapp": {**wa, "state": state}}), NOW)[0])
        self.assertIn("no group message for 73 hours", sw.problems(self.feed(collectors={"whatsapp": {**wa, "state": "CONNECTED", "last_msg": ago(73 * 60)}}), NOW)[0])

    def test_pipeline_stopped_or_all_failing(self):
        self.assertEqual(sw.problems(self.feed(runs=[{"ts": ago(370), "ok": True}]), NOW), [])   # nothing waiting: a run every 6 h
        self.assertIn("logged nothing for 500 minutes", sw.problems(self.feed(runs=[{"ts": ago(500), "ok": True}]), NOW)[0])
        self.assertIn("all failed", sw.problems(self.feed(runs=[{"ts": ago(5), "ok": False}] * 6), NOW)[0])


if __name__ == "__main__":
    unittest.main()
