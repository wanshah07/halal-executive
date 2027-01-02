"""A headline the AI turned down is not sent to it again; a skipped one is."""
import datetime as dt, json, os, pathlib, sys, tempfile, types, unittest
from unittest import mock

os.environ.setdefault("HE_API_URL", "http://x")
sys.path.insert(0, str(pathlib.Path(__file__).parent))
try:
    import feedparser  # noqa: F401
except ImportError:
    sys.modules["feedparser"] = types.SimpleNamespace(parse=None)
import news_sweep as n


class NewsMemory(unittest.TestCase):
    def test_rejected_headlines_are_remembered(self):
        when = dt.datetime.now(dt.timezone.utc).timetuple()

        class E(dict):
            __getattr__ = dict.get
        entries = [E(title=f"Headline {i} - Paper", link=f"https://a.my/{i}", summary="", published_parsed=when) for i in range(3)]
        asked = []

        def ai(messages, **k):
            asked.append(messages[1]["content"])
            return {"provider": "P", "model": "m", "json": {"items": [{"i": 0, "relevant": True, "category": "cert", "summary_en": "x", "summary_bm": "x"}, {"i": 1, "relevant": False}]}}
        with tempfile.TemporaryDirectory() as d, mock.patch.object(n, "SEEN", pathlib.Path(d) / "s" / "r.json"), \
                mock.patch.object(n.feedparser, "parse", lambda u: types.SimpleNamespace(entries=entries)), \
                mock.patch.object(n, "DEFAULT_FEEDS", ["https://a.my/rss"]), mock.patch.dict(os.environ, {"NEWS_FEEDS": ""}), \
                mock.patch.object(n.he_api, "read", lambda *a, **k: []), mock.patch.object(n.he_api, "upsert") as up, \
                mock.patch.object(n.he_api, "run_log"), mock.patch.object(n.llm_router, "complete_json", ai):
            n.run()
            self.assertEqual(len(up.call_args[0][1]), 1)
            self.assertEqual(len(json.loads(n.SEEN.read_text())), 1)
            n.run()
        self.assertIn("Headline 1", asked[0])
        self.assertNotIn("Headline 1", asked[1])   # turned down: not asked again
        self.assertIn("Headline 2", asked[1])      # the AI skipped it: asked again


if __name__ == "__main__":
    unittest.main()
