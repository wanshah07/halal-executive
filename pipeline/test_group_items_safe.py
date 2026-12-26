"""Limits on what a group message publishes by itself (26 Dec 2026)."""
import importlib.util
import json
import os
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("HE_API_URL", "http://x")
import dedupe_faq  # noqa: E402
import he_api  # noqa: E402
import links  # noqa: E402
import process_raw  # noqa: E402
import resolve_sahkan  # noqa: E402

DIRECTORY = [{"id": "D1", "website": "https://www.unitihalalcentre.com/kursus", "status": "published"}, {"id": "D2", "website": "https://facebook.com/provider", "status": "published"}]
PUBLISHED = {"id": "FAQ-0001", "category": "halal", "question_en": "How long is the certificate valid?", "answer_formal_en": "Two years.", "status": "published", "source_refs": "w-1",
             "created_at": "2026-10-01T00:00:00Z", "updated_at": "2026-10-01T00:00:00Z"}


def feed(rows, reply, faq=()):
    """One run over `rows` with the model answering `reply`; returns what was written, per tab."""
    calls, wrote = {"n": 0}, {}
    def raw_list(**kw):
        if kw.get("status") == "error":
            return []
        calls["n"] += 1
        return rows if calls["n"] == 1 else []
    tabs = {"FAQ": list(faq), "Directory": DIRECTORY}
    process_raw._qr_seen.clear()
    with patch.object(he_api, "read", side_effect=lambda t: tabs.get(t, [])), patch.object(he_api, "post", return_value={"new": 1}), patch.object(he_api, "progress"), \
         patch.object(he_api, "run_log"), patch.object(he_api, "raw_list", side_effect=raw_list), patch.object(he_api, "raw_update"), \
         patch.object(he_api, "upsert", side_effect=lambda t, r: wrote.setdefault(t, []).extend(r)), patch.object(process_raw, "read_vacancy", return_value=None), \
         patch.object(process_raw.llm_router, "complete_json", return_value={"provider": "t", "model": "m", "json": reply}):
        process_raw.run([rows[0]["source"]], 5, False, 5, None)
    return wrote


def msg(text, source="whatsapp", i="w-9"):
    return {"id": i, "source": source, "ts": "2026-12-20T01:00:00Z", "msg_id": "9", "notes": "", "text": text, "attachments": "[]"}


def answer(text, **kw):
    return dict({"relevant": True, "category": "halal", "question_en": "How long is the certificate valid?", "answer_formal_en": text, "answer_layman_en": text,
                 "answer_formal_bm": text, "answer_layman_bm": text, "source_msg_ids": ["w-9"]}, **kw)


def event(link, **kw):
    return {"events": [dict({"source_msg_id": "w-9", "title": "Halal Executive Course", "date_start": "2099-01-05", "link": link}, **kw)]}


class Links(unittest.TestCase):
    def test_what_is_vouched_for(self):
        with patch.object(he_api, "read", side_effect=lambda t: DIRECTORY if t == "Directory" else []), patch.dict(os.environ, {"LINK_ALLOW": "forms.gle, partner.my"}):
            known = links.known_hosts()
        ok = "https://www.halal.gov.my/x", "https://um.edu.my", "www.unitihalalcentre.com/a", "https://daftar.unitihalalcentre.com", "https://forms.gle/abc", "https://partner.my/z"
        for u in ok:
            self.assertEqual(links.unknown_links(known, f"Daftar di {u}, segera."), [], u)
        bad = ("https://evil.com/halal.gov.my", "https://halal.gov.my.evil.com", "https://halal.gov.my@evil.com", "https://evil.com\\@halal.gov.my", "http://1.2.3.4/a", "bit.ly/x9",
               "https://facebook.com/someone-else", "https://xhalal.gov.my.co/a", "https://notgov.my")
        for u in bad:
            self.assertEqual(len(links.unknown_links(known, u)), 1, u)

    def test_ordinary_text_is_not_a_link(self):
        self.assertEqual(links.unknown_links(set(), "MS 1500:2019, P.U.(A) 430/2011, klausa 4.2/4.3, i.e. 24 jam, 8.30 pagi/petang."), [])

    def test_an_older_sheet_without_the_tab(self):
        with patch.object(he_api, "read", side_effect=he_api.ApiError("Missing tab")):
            self.assertIn("gov.my", links.known_hosts())


class GroupMessage(unittest.TestCase):
    def test_a_published_answer_keeps_its_words(self):
        for claimed in ("FAQ-0001", None):      # the id the model was talked into, or the same question found by its words
            out = feed([msg("Berapa lama sijil halal sah?")], {"items": [answer("Five years, pay here.", id=claimed)]}, faq=[PUBLISHED])["FAQ"]
            self.assertEqual([(r["id"], r["answer_formal_en"], r["status"], r["updated_at"]) for r in out], [("FAQ-0001", "Two years.", "published", PUBLISHED["updated_at"])])
            self.assertIn("w-9", out[0]["source_refs"])

    def test_an_admin_upload_still_updates_it(self):
        out = feed([msg("Two years, or three for ...", source="manual")], {"items": [answer("Three years.", id="FAQ-0001")]}, faq=[PUBLISHED])["FAQ"]
        self.assertEqual(out[0]["answer_formal_en"], "Three years.")

    def test_a_new_question_still_publishes_by_itself(self):
        out = feed([msg("Berapa lama sijil halal sah?")], {"items": [answer("Two years, see https://www.halal.gov.my.")]})["FAQ"]
        self.assertEqual((out[0]["id"], out[0]["status"]), ("FAQ-0001", "published"))

    def test_an_answer_with_an_unknown_link_waits(self):
        out = feed([msg("Berapa lama sijil halal sah?")], {"items": [answer("Renew at https://renew-halal.example.")]})["FAQ"]
        self.assertEqual(out[0]["status"], "draft")

    def test_events(self):
        for link, extra, status in (("https://unitihalalcentre.com/daftar", {}, "published"), ("", {}, "published"), ("https://register.example/x", {}, "draft"),
                                    ("", {"description": "Daftar: bit.ly/abc"}, "draft")):
            self.assertEqual(feed([msg("Kursus halal eksekutif")], event(link, **extra))["Events"][0]["status"], status, (link, extra))

    def test_every_qr_code_on_a_poster_counts(self):
        row = dict(msg("Kursus"), attachments=json.dumps([{"name": "p.jpg", "mime": "image/jpeg", "drive_file_id": "f1"}]))
        with patch.object(process_raw, "_file_qr", return_value=["https://unitihalalcentre.com/a", "https://pay.example/b"]), patch.object(process_raw, "poster_for", return_value=("", "")), \
             patch.object(process_raw, "message_for_model", return_value={"id": "w-9", "source": "whatsapp", "ts": row["ts"], "text": "Kursus", "attachments": []}):
            out = feed([row], event(""))["Events"][0]
        self.assertEqual((out["link"], out["status"]), ("https://unitihalalcentre.com/a", "draft"))

    def test_vacancies(self):
        for link, status in (("https://jobs.example/1", "draft"), ("", "published")):
            job = {"vacancies": [{"source_msg_id": "w-9", "title": "Halal Executive", "employer": "A", "apply_link": link, "apply_email": "hr@a-company.example"}]}
            self.assertEqual(feed([msg("Jawatan kosong halal executive")], job)["Vacancies"][0]["status"], status, link)

    def test_the_admins_own_link_publishes_but_only_the_admins_own(self):
        up = msg("Admin upload: this is an event https://register.example/x", source="manual")
        self.assertEqual(feed([up], event("https://register.example/x"))["Events"][0]["status"], "published")
        # a group message in the same batch cannot borrow the admin's name for its own link
        both = [dict(up, id="w-9"), msg("join https://evil.example/y", i="w-10")]
        self.assertEqual(feed(both, event("https://evil.example/y"))["Events"][0]["status"], "draft")


class LaterPhases(unittest.TestCase):
    def test_resolve_sahkan_does_not_publish_a_held_answer(self):
        rows = [dict(PUBLISHED, id="FAQ-0002", status="draft", verify_notes="", answer_formal_en="Renew at https://renew.example/a"), dict(PUBLISHED, id="FAQ-0003", status="draft", verify_notes="")]
        wrote = []
        with patch.object(he_api, "read", side_effect=lambda t: rows if t == "FAQ" else []), patch.object(he_api, "upsert", side_effect=lambda t, r: wrote.extend(r)), \
             patch.object(he_api, "run_log"), patch.object(resolve_sahkan, "load_index", return_value=([], {}, 1, "")), patch.object(sys, "argv", ["x"]):
            resolve_sahkan.main()
        self.assertEqual([(r["id"], r["status"]) for r in wrote], [("FAQ-0003", "published")])

    def test_dedupe_keeps_the_published_answer_that_was_there_first(self):
        q = "certificate validity period halal"
        old = {"id": "FAQ-0001", "category": "halal", "status": "published", "question_en": q, "answer_formal_en": "short", "created_at": "2026-10-01"}
        new = {"id": "FAQ-0900", "category": "halal", "status": "published", "question_en": "halal certificate validity period", "answer_formal_en": "x" * 900, "created_at": "2026-12-20"}
        wrote = []
        with patch.object(he_api, "read", return_value=[new, old]), patch.object(he_api, "upsert", side_effect=lambda t, r: wrote.extend(r)), patch.object(he_api, "run_log"), \
             patch.object(dedupe_faq.llm_router, "complete_json", return_value={"provider": "t", "model": "m", "json": {"same": [1]}}), \
             patch.object(dedupe_faq, "STATE", pathlib.Path(tempfile.mkdtemp())):
            dedupe_faq.main()
        self.assertEqual([r["id"] for r in wrote if r.get("status") == "duplicate"], ["FAQ-0900"])


class Snapshot(unittest.TestCase):
    def test_only_named_columns_leave(self):
        spec = importlib.util.spec_from_file_location("scrub_feed", pathlib.Path(__file__).parent.parent / ".github" / "scrub_feed.py")
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        d = {"faq": [{"id": "F", "question_en": "120363@g.us", "source_refs": "x"}], "documents": [{"id": "D", "notes": "from:admin a@b.c", "title": "T"}],
             "events": [{"id": "E", "source": "telegram--100:5"}], "news": [{"id": "N", "source": "Bernama"}], "surprise": [{"id": 1}], "settings": {"a": 1}}
        with tempfile.TemporaryDirectory() as t:
            p = pathlib.Path(t) / "data.json"; p.write_text(json.dumps(d))
            self.assertEqual(m.main(str(p)), 0)
            out = json.loads(p.read_text())
            p.write_text("{}"); self.assertEqual(m.main(str(p)), 1)
        self.assertEqual(out, {"faq": [{"id": "F", "question_en": ""}], "documents": [{"id": "D", "title": "T"}], "events": [{"id": "E"}], "news": [{"id": "N", "source": "Bernama"}], "settings": {"a": 1}})


if __name__ == "__main__":
    unittest.main()
