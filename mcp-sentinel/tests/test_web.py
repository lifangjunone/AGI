from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

from helpers import FIXTURES

from mcp_sentinel.db import HistoryStore
from mcp_sentinel.scanner import scan
from mcp_sentinel.web import make_server


class HistoryStoreTests(unittest.TestCase):
    def test_record_list_and_get(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = HistoryStore(Path(temporary) / "history.db")
            result = scan([str(FIXTURES / "clean")])
            scan_id = store.record(result, exit_code=0, command="mcp-sentinel scan fixtures/clean")
            self.assertEqual(scan_id, 1)
            scans = store.list_scans()
            self.assertEqual(len(scans), 1)
            self.assertEqual(scans[0]["id"], 1)
            self.assertEqual(scans[0]["counts"]["total"], 0)
            detail = store.get_scan(1)
            self.assertIsNotNone(detail)
            self.assertEqual(detail["result"]["counts"]["total"], 0)
            self.assertEqual(detail["sarif"]["version"], "2.1.0")
            self.assertIsNone(store.get_scan(99))

    def test_latest_returns_most_recent(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = HistoryStore(Path(temporary) / "history.db")
            clean = scan([str(FIXTURES / "clean")])
            dirty = scan([str(FIXTURES / "known-bad")])
            store.record(clean, exit_code=0, command="scan clean")
            store.record(dirty, exit_code=2, command="scan known-bad")
            latest = store.latest()
            self.assertEqual(latest["id"], 2)
            self.assertEqual(latest["exit_code"], 2)
            self.assertGreater(latest["counts"]["critical"], 0)

    def test_findings_rows_are_written(self):
        with tempfile.TemporaryDirectory() as temporary:
            database = Path(temporary) / "history.db"
            store = HistoryStore(database)
            result = scan([str(FIXTURES / "poisoned")])
            store.record(result, exit_code=2, command="scan poisoned")
            import sqlite3

            connection = sqlite3.connect(database)
            count = connection.execute("SELECT COUNT(*) FROM findings").fetchone()[0]
            connection.close()
            self.assertEqual(count, len(result.findings))
            self.assertGreater(count, 0)


class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        store = HistoryStore(Path(cls.temporary.name) / "history.db")
        result = scan([str(FIXTURES / "risky"), str(FIXTURES / "poisoned")])
        store.record(result, exit_code=2, command="mcp-sentinel scan fixtures/risky fixtures/poisoned")
        cls.store = store
        cls.httpd = make_server(store, "127.0.0.1", 0)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.thread.join(timeout=3)
        cls.temporary.cleanup()

    def fetch(self, path: str):
        return urlopen(f"http://127.0.0.1:{self.port}{path}", timeout=5)

    def test_dashboard_html(self):
        response = self.fetch("/")
        body = response.read().decode("utf-8")
        self.assertEqual(response.status, 200)
        self.assertIn("MCP", body)
        self.assertIn("SENTINEL", body)
        self.assertIn("getJSON('api/scans')", body)

    def test_health(self):
        payload = json.loads(self.fetch("/healthz").read())
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["version"], "0.1.0")

    def test_scan_list(self):
        payload = json.loads(self.fetch("/api/scans").read())
        self.assertEqual(len(payload), 1)
        self.assertEqual(payload[0]["id"], 1)
        self.assertEqual(payload[0]["max_severity"], "critical")

    def test_scan_detail(self):
        payload = json.loads(self.fetch("/api/scans/1").read())
        self.assertEqual(payload["id"], 1)
        self.assertGreater(len(payload["result"]["findings"]), 0)
        self.assertEqual(payload["sarif"]["version"], "2.1.0")

    def test_sarif_download(self):
        response = self.fetch("/api/sarif/1")
        self.assertEqual(response.status, 200)
        self.assertIn("sarif", response.headers.get("Content-Type", ""))
        payload = json.loads(response.read())
        self.assertEqual(payload["version"], "2.1.0")
        self.assertGreater(len(payload["runs"][0]["results"]), 0)

    def test_unknown_scan_returns_404(self):
        with self.assertRaises(HTTPError) as context:
            self.fetch("/api/scans/999")
        self.assertEqual(context.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
