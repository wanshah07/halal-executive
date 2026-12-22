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
        lr._down_at, lr._backup_off = 0.0, False      # each run is a new process
        lr._rules = {}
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


class BackupTest(OutageTest):
    """Wanshah 3 answers text through Code.gs, and only when no text AI answers."""
    def setUp(self):
        super().setUp()
        self.keep[(lr.requests, "post")] = lr.requests.post
        lr._cfg = {"mode": "auto", "strict": False, "model": {}, "fast": {}, "backup": True}
        self.k3, self.reply = [], {"ok": True, "text": json.dumps(EMPTY), "provider": "KIOS", "model": "gpt-6-sol"}

        def post(url, data=None, **k):
            b = json.loads(data)
            self.k3.append(b)
            r = self.reply(b) if callable(self.reply) else self.reply
            return Resp(200, json.dumps(r))
        lr.requests.post = post

    # The inherited outage tests describe a hub without the backup.
    test_ten_runs_of_outage_lose_nothing_and_then_everything_is_read = None
    test_messages_lost_to_an_earlier_outage_come_back = None

    def test_both_down_wanshah_3_reads_everything(self):
        self.ai(lambda t: QUOTA)
        self.assertEqual(self.run_it(), 0)
        self.assertEqual(self.status(), {"skipped": 25})
        self.assertEqual({b["action"] for b in self.k3}, {"llm_backup"})
        self.assertIn("KIOS", str(self.logs[-1]))

    def test_never_asked_while_a_text_ai_answers(self):
        self.ai(lambda t: Resp(500, "boom") if "soalan halal 7\"" in t else GOOD)   # one bad message, AIs fine
        for _ in range(3):
            self.run_it()
        self.assertEqual(self.k3, [])
        self.assertEqual(self.status(), {"skipped": 24, "error": 1})

    def test_limit_reached_messages_wait_and_it_is_not_asked_again(self):
        self.ai(lambda t: QUOTA)
        self.reply = {"ok": False, "error": "backup daily limit reached (200)"}
        self.assertEqual(self.run_it(), 1)
        self.assertEqual((self.status(), len(self.k3)), ({"new": 25}, 1))

    def test_older_codegs_or_switched_off(self):
        self.ai(lambda t: QUOTA)
        self.reply = {"ok": False, "error": "unknown action llm_backup"}
        self.run_it()
        self.assertEqual(self.status(), {"new": 25})
        self.k3.clear()
        for cfg in ({"backup": False}, {"mode": "AFIQ", "strict": True, "backup": True}, {}):
            lr._cfg = cfg
            self.run_it()
        self.assertEqual((self.k3, self.status()), ([], {"new": 25}))

    def test_a_message_the_backup_cannot_read_costs_a_try(self):
        self.ai(lambda t: QUOTA)
        self.reply = lambda b: {"ok": False, "error": "KIOS HTTP 500: x"} if "soalan halal 7\"" in b["messages"][-1]["content"] else {"ok": True, "text": json.dumps(EMPTY), "model": "m"}
        self.run_it()
        self.assertEqual((self.raw["R7"]["status"], self.raw["R7"]["notes"][:5]), ("new", "try 1"))
        self.assertEqual(self.status(), {"skipped": 24, "new": 1})

    def test_the_text_ais_are_tried_again_after_five_minutes(self):
        self.ai(lambda t: QUOTA)
        lr._down_at, lr._backup_off = 0.0, False
        self.assertEqual(lr.complete_json([{"role": "user", "content": "x"}])["provider"], "KIOS")
        n = self.calls
        lr.complete_json([{"role": "user", "content": "x"}])
        self.assertEqual(self.calls, n, "not hammered while known to be down")
        lr._down_at -= lr.DOWN_FOR + 1
        self.ai(lambda t: GOOD)
        self.assertIn(lr.complete_json([{"role": "user", "content": "x"}])["provider"], ("AFIQ", "MIRELD"))


class WrongFormTest(BackupTest):
    """An AI that ignores the form asked for must never mark a message as read (22 Dec 2026)."""
    CHAT = Resp(200, json.dumps({"choices": [{"message": {"content": json.dumps({"replies": [{"to": "R1", "text": "Waalaikumussalam"}]})}}]}))

    def test_nobody_keeps_the_form_messages_wait(self):
        lr._cfg["backup"] = False
        self.ai(lambda t: self.CHAT)
        for _ in range(10):
            self.assertEqual(self.run_it(), 1)
        self.assertEqual(self.status(), {"new": 25})
        self.assertTrue(all("try" not in str(r.get("notes") or "") for r in self.raw.values()))

    def test_wanshah_3_takes_over(self):
        self.ai(lambda t: self.CHAT)
        self.assertEqual(self.run_it(), 0)
        self.assertEqual(self.status(), {"skipped": 25})
        self.assertIn("KIOS", str(self.logs[-1]))

    def test_wanshah_3_ignores_it_too(self):
        self.ai(lambda t: self.CHAT)
        self.reply = {"ok": True, "text": '{"replies": []}', "model": "m"}
        self.assertEqual(self.run_it(), 1)
        self.assertEqual(self.status(), {"new": 25})

    def test_one_text_that_upsets_every_ai_does_not_block_the_queue(self):
        lr._cfg["backup"] = False
        self.ai(lambda t: self.CHAT if "soalan halal 7\"" in t else GOOD)
        for _ in range(3):
            self.run_it()
        self.assertEqual(self.status(), {"skipped": 24, "error": 1})


class LostRulesTest(OutageTest):
    """A gateway that throws the system message away: the rules go into the question (22 Dec 2026)."""
    test_ten_runs_of_outage_lose_nothing_and_then_everything_is_read = None
    test_messages_lost_to_an_earlier_outage_come_back = None

    def gateway(self, sees_system):
        self.sent = []

        def post(p, key, model, messages, *a):
            self.sent.append(messages)
            seen = "\n".join(str(m["content"]) for m in messages if sees_system or m["role"] != "system")
            say = '{"fruit":"MANGGIS"}' if "MANGGIS" in seen else json.dumps(EMPTY) if "Return JSON only" in seen else '{"replies": []}'
            return Resp(200, json.dumps({"choices": [{"message": {"content": say}}]}))
        lr._post = post

    def test_rules_lost_then_put_into_the_question(self):
        self.gateway(False)
        self.assertEqual(self.run_it(), 0)
        self.assertEqual(self.status(), {"skipped": 25})
        self.assertEqual([m["role"] for m in self.sent[-1]], ["user"])
        self.assertIn("END OF INSTRUCTIONS", self.sent[-1][0]["content"])

    def test_a_model_that_sees_them_is_sent_nothing_different(self):
        self.gateway(True)
        self.assertEqual(self.run_it(), 0)
        self.assertTrue(all(m[0]["role"] == "system" for m in self.sent))
        n = len(self.sent)
        lr.complete_json([{"role": "system", "content": "Return JSON only"}, {"role": "user", "content": "x"}])
        self.assertLessEqual(len(self.sent) - n, 3)

    def test_fold_keeps_a_picture(self):
        m = lr.fold([{"role": "system", "content": "R"}, {"role": "user", "content": [{"type": "image_url"}]}])
        self.assertEqual([x["type"] for x in m[0]["content"]], ["text", "image_url"])


class SmallCallsTest(OutageTest):
    test_ten_runs_of_outage_lose_nothing_and_then_everything_is_read = None
    test_messages_lost_to_an_earlier_outage_come_back = None

    def test_calls_grow_again_after_a_failure(self):
        sizes, state = [], {"n": 0}

        def fn(t):
            if "soalan" not in t:
                return GOOD
            sizes.append(t.count("soalan halal"))
            state["n"] += 1
            return Resp(500, "slow") if state["n"] <= 6 else GOOD     # three rounds of two providers
        self.ai(fn)
        self.run_it()
        self.assertEqual(self.status(), {"skipped": 25})
        self.assertGreater(sizes[-1], 3)

    def test_a_thinking_model_that_said_nothing_gets_more_room(self):
        room = []
        lr._post = lambda p, key, model, messages, json_mode, max_tokens, *a: room.append(max_tokens) or (GOOD if max_tokens > 3000 else Resp(200, '{"choices":[{"message":{"content":""}}]}'))
        self.assertTrue(lr.complete_json([{"role": "user", "content": "x"}], max_tokens=3000, need=("items",))["json"])
        self.assertEqual(room, [3000, 9000])

    def test_quick_model_down_the_main_one_does_the_work(self):
        lr.fast_model, tried = lambda *a, **k: "quick", []
        lr._post = lambda p, key, model, *a: tried.append(model) or (QUOTA if model == "quick" else GOOD)
        self.assertEqual(lr.complete_json([{"role": "user", "content": "x"}], fast=True)["model"], "m")
        self.assertEqual(tried, ["quick", "m"])

    def test_quick_model_down_main_model_up_is_not_an_outage(self):
        lr.fast_model = lambda *a, **k: "quick"
        lr._post = lambda p, key, model, *a: QUOTA if model == "quick" else GOOD
        self.assertTrue(lr.alive())

    def test_the_backup_gets_the_rules_in_the_question(self):
        got, keep = [], lr.requests.post
        lr._cfg, lr._backup_off = {"mode": "auto", "backup": True}, False
        lr.requests.post = lambda url, data=None, **k: got.append(json.loads(data)) or Resp(200, json.dumps({"ok": True, "text": "x"}))
        try:
            lr._backup([{"role": "system", "content": "RULES"}, {"role": "user", "content": "q"}])
        finally:
            lr.requests.post = keep
        self.assertEqual([m["role"] for m in got[0]["messages"]], ["user"])

    def test_reread_picks_only_what_the_backup_read_then(self):
        import reread_backup
        row = lambda i, m, t, s="skipped": {"id": i, "model": m, "processed_at": t, "status": s}
        rows = [row("a", "KIOS:x", "2026-12-22T16:31:56Z"), row("b", "AFIQ:y", "2026-12-22T16:31:56Z"), row("c", "KIOS:x", "2026-12-22T18:00:00Z"), row("d", "KIOS:x", "2026-12-22T16:36:06Z", "processed"), row("e", "KIOS:x", "2026-12-01T00:00:00Z")]
        self.assertEqual(reread_backup.picked(rows, "2026-12-22T17:30"), ["a", "d"])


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
