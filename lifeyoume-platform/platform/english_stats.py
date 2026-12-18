"""Anonymous browser-level usage statistics. No IP, user agent, or input text stored."""
import hashlib
import hmac
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

EVENTS = {"page_view", "lesson_start", "lesson_complete"}

class EnglishStats:
    def __init__(self, path):
        self.path = Path(path)

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.path, timeout=5)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        connection.executescript("""
        CREATE TABLE IF NOT EXISTS english_events (
            event_id TEXT PRIMARY KEY, visitor TEXT NOT NULL, event TEXT NOT NULL,
            scene TEXT NOT NULL, created_at INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS english_events_time ON english_events(created_at);
        CREATE INDEX IF NOT EXISTS english_events_visitor ON english_events(visitor, created_at);
        """)
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def record(self, payload, secret, now=None):
        import re
        now = int(time.time()) if now is None else now
        if not isinstance(payload, dict):
            raise ValueError("invalid_event")
        event = payload.get("event")
        visitor = payload.get("visitor", "")
        event_id = payload.get("event_id", "")
        scene = payload.get("scene", "")
        if event not in EVENTS or not isinstance(visitor, str) or not isinstance(event_id, str):
            raise ValueError("invalid_event")
        if not re.fullmatch(r"[a-zA-Z0-9-]{16,80}", visitor) or not re.fullmatch(r"[a-zA-Z0-9-]{16,80}", event_id):
            raise ValueError("invalid_identifier")
        if not isinstance(scene, str) or not re.fullmatch(r"[a-z0-9_-]{0,80}", scene):
            raise ValueError("invalid_scene")
        if event != "page_view" and not scene:
            raise ValueError("missing_scene")
        hashed = hmac.new(secret.encode(), visitor.encode(), hashlib.sha256).hexdigest()
        with self.connect() as db:
            if db.execute("SELECT 1 FROM english_events WHERE event_id=?", (event_id,)).fetchone():
                return False
            count = db.execute("SELECT COUNT(*) FROM english_events WHERE visitor=? AND created_at>=?",
                               (hashed, now-86400)).fetchone()[0]
            if count >= 200:
                raise OverflowError("rate_limited")
            db.execute("INSERT OR IGNORE INTO english_events VALUES (?,?,?,?,?)",
                       (event_id, hashed, event, scene, now))
        return True

    def summary(self, now=None):
        now = int(time.time()) if now is None else now
        result = {}
        with self.connect() as db:
            for label, since in [("24h", now-86400), ("7d", now-7*86400), ("all", 0)]:
                row = db.execute("""
                SELECT COUNT(DISTINCT visitor) AS visitors,
                SUM(event='page_view') AS views,
                COUNT(DISTINCT CASE WHEN event='lesson_start' THEN visitor END) AS learners,
                SUM(event='lesson_start') AS starts,
                SUM(event='lesson_complete') AS completions
                FROM english_events WHERE created_at>=?
                """, (since,)).fetchone()
                result[label] = {key: int(row[key] or 0) for key in row.keys()}
            result["scenes"] = [dict(row) for row in db.execute("""
                SELECT scene, COUNT(DISTINCT CASE WHEN event='lesson_start' THEN visitor END) AS learners,
                SUM(event='lesson_start') AS starts, SUM(event='lesson_complete') AS completions
                FROM english_events WHERE event!='page_view'
                GROUP BY scene ORDER BY starts DESC LIMIT 30
            """)]
        return result
