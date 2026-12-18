import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "platform"))
from english_stats import EnglishStats

class EnglishStatsTests(unittest.TestCase):
    def test_unique_visitors_events_and_retry(self):
        with tempfile.TemporaryDirectory() as folder:
            stats = EnglishStats(Path(folder) / "stats.db")
            def event(identifier, kind, visitor="a"*20):
                return {"event_id": identifier*20, "event": kind, "visitor": visitor,
                        "scene": "" if kind == "page_view" else "coffee"}
            stats.record(event("1", "page_view"), "secret", now=1000000)
            self.assertFalse(stats.record(event("1", "page_view"), "secret", now=1000000))
            stats.record(event("2", "page_view"), "secret", now=1000000)
            stats.record(event("3", "lesson_start"), "secret", now=1000000)
            stats.record(event("4", "lesson_complete"), "secret", now=1000000)
            stats.record(event("5", "page_view", "b"*20), "secret", now=1000000)
            result = stats.summary(now=1000000)
            self.assertEqual(result["24h"], {
                "visitors": 2, "views": 3, "learners": 1, "starts": 1, "completions": 1,
            })
            self.assertEqual(stats.summary(now=1100000)["24h"]["visitors"], 0)
            with stats.connect() as db:
                self.assertNotEqual(db.execute("SELECT visitor FROM english_events LIMIT 1").fetchone()[0], "a"*20)
            with self.assertRaises(ValueError):
                stats.record({"event": "anything"}, "secret")
