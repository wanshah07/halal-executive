"""An AI outage costs a message nothing; a message the AIs cannot read still stops after 3 tries (22 Dec 2026)."""
import datetime as dt
import json
import os
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("HE_API_URL", "http://x")
os.environ["STATE_DIR"] = tempfile.mkdtemp()
import event_qr  # noqa: E402
import he_api  # noqa: E402
import llm_router as lr  # noqa: E402
import process_raw as pr  # noqa: E402

EMPTY = {"items": [], "documents": [], "events": [], "guidelines": [], "vacancies": []}


class Resp:
    def __init__(self, code, text):
        self.status_code, self.text = code, text

    def json(self):
        return json.loads(self.text)


QUOTA = Resp(429, '{"error":{"type":"insufficient_quota","message":"Token quota exhausted."}}')
GOOD = Resp(200, json.dumps({"choices": [{"message": {"content": json.dumps(EMPTY)}}]}))


class OutageTest(unittest.TestCase):
    def setUp(self):
        self.keep = {(m, k): getattr(m, k) for m, k in ((lr, "_post"), (lr, "BUSY_WAIT"), (lr, "other_models"), (lr, "resolve_model"), (lr, "fast_model"), (lr.time, "sleep"),
                     (he_api, "read"), (he_api, "raw_list"), (he_api, "raw_update"), (he_api, "post"), (he_api, "progress"), (he_api, "run_log"), (he_api, "upsert"))}
        os.environ["MIRELD_API_KEY"] = os.environ["AFIQ_API_KEY"] = "x"
        lr._cfg, lr.BUSY_WAIT, lr.time.sleep = {}, 0, lambda s: None
        lr.other_models, lr.resolve_model, lr.fast_model = lambda *a, **k: [], lambda *a, **k: "m", lambda *a, **k: "m"
        self.raw = {f"R{i}": {"id": f"R{i}", "source": "whatsapp", "status": "new", "notes": "", "text": f"soalan halal {i}", "attachments": "[]", "ts": "2026-12-22"} for i in range(25)}
        self.logs, self.calls = [], 0
        he_api.read = lambda tab: []
        he_api.upsert = lambda *a, **k: None
        he_api.post = lambda *a, **k: {"new": len(self.raw)}
        he_api.progress = lambda *a, **k: None
        he_api.run_log = lambda *a, **k: self.logs.append(a)
        he_api.raw_list = lambda status="new", source=None, limit=50, attachments=None: [dict(r) for r in self.raw.values() if r["status"] == status and r["source"] == source][:limit]

        def upd(ids, **p):
            for i in ids:
                self.raw[i].update(p)
        he_api.raw_update = upd

    def tearDown(self):
        for (m, k), v in self.keep.items():
            setattr(m, k, v)

    def ai(self, fn):
        def post(p, key, model, messages, *a):
            self.calls += 1
            return fn(messages[-1]["content"])
        lr._post = post

    def run_it(self):
        return pr.run(["whatsapp"], 100, False)

    def status(self):
        out = {}
        for r in self.raw.values():
            out[r["status"]] = out.get(r["status"], 0) + 1
        return out

    def test_ten_runs_of_outage_lose_nothing_and_then_everything_is_read(self):
        self.ai(lambda t: QUOTA)
        for _ in range(10):
            self.assertEqual(self.run_it(), 1)
        self.assertEqual(self.status(), {"new": 25})
        self.assertTrue(all(r["notes"] == "" for r in self.raw.values()))
        self.assertIn("lose no try", str(self.logs[-1]))
        self.assertLess(self.calls, 60, "an outage stops the run at once")
        self.ai(lambda t: GOOD)
        self.assertEqual(self.run_it(), 0)
        self.assertEqual(self.status(), {"skipped": 25})

    def test_messages_lost_to_an_earlier_outage_come_back(self):
        for r in self.raw.values():
            r.update(status="error", notes="try 3: model unavailable")
        self.raw["R0"]["notes"] = "try 3: KeyError: x"          # a real failure stays
        self.ai(lambda t: GOOD)
        self.run_it()
        self.assertEqual(self.status(), {"skipped": 24, "error": 1})

    def test_one_unreadable_message_is_found_and_stops_after_three_tries(self):
        # Not refused: the gateways answer everything except the batch that holds R7.
        self.ai(lambda t: Resp(500, "boom") if "soalan halal 7\"" in t else GOOD)
        for n in (1, 2):
            self.run_it()
            self.assertEqual((self.raw["R7"]["status"], self.raw["R7"]["notes"][:5]), ("new", f"try {n}"))
        self.run_it()
        self.assertEqual(self.status(), {"skipped": 24, "error": 1})
        self.run_it()
        self.assertEqual(self.raw["R7"]["status"], "error", "it is not queued for ever")

    def test_a_short_rate_limit_is_waited_out(self):
        seen = []

        def fn(t):
            seen.append(t)
            return QUOTA if len(seen) <= 2 else GOOD
        self.ai(fn)
        self.assertEqual(self.run_it(), 0)
        self.assertEqual(self.status(), {"skipped": 25})


class LastDayTest(unittest.TestCase):
    def test_same_rule_as_codegs_and_the_page(self):
        for c in json.loads((pathlib.Path(__file__).parent / "event_day_cases.json").read_text("utf8")):
            self.assertEqual(pr.event_last_day(c["e"]), c["last"], c["name"])

    def test_a_running_course_and_a_calendar_are_not_past(self):
        today = dt.datetime.now(pr.MYT).date()
        d = lambda n: (today + dt.timedelta(days=n)).isoformat()  # noqa: E731
        self.assertFalse(pr.event_past({"title": "Course", "date_start": d(-1), "date_end": d(1)}, d(0)))
        self.assertTrue(pr.event_past({"title": "Course", "date_start": d(-1)}, d(0)))
        self.assertFalse(event_qr.finished({"title": "Course", "date_start": d(-1), "date_end": d(1)}, today))
        self.assertTrue(event_qr.finished({"title": "Course", "date_start": d(-3), "date_end": d(-1)}, today))


if __name__ == "__main__":
    unittest.main()
