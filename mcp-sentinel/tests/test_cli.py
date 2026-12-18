from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from helpers import FIXTURES

from mcp_sentinel.cli import main


def run_cli(*arguments: str) -> tuple[int, str, str]:
    stdout, stderr = io.StringIO(), io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        code = main(list(arguments))
    return code, stdout.getvalue(), stderr.getvalue()


class ScanCommandTests(unittest.TestCase):
    def test_clean_scan_passes(self):
        with tempfile.TemporaryDirectory() as temporary:
            code, stdout, _stderr = run_cli(
                "scan",
                str(FIXTURES / "clean"),
                "--no-color",
                "--db",
                str(Path(temporary) / "history.db"),
            )
        self.assertEqual(code, 0)
        self.assertIn("No findings", stdout)
        self.assertIn("PASS", stdout)

    def test_risky_scan_fails_gate(self):
        with tempfile.TemporaryDirectory() as temporary:
            code, stdout, _stderr = run_cli(
                "scan",
                str(FIXTURES / "risky"),
                str(FIXTURES / "poisoned"),
                "--no-color",
                "--db",
                str(Path(temporary) / "history.db"),
            )
        self.assertEqual(code, 2)
        self.assertIn("FAIL", stdout)
        self.assertIn("MCP030", stdout)

    def test_fail_on_none_disables_gate(self):
        with tempfile.TemporaryDirectory() as temporary:
            code, _stdout, _stderr = run_cli(
                "scan",
                str(FIXTURES / "risky"),
                "--fail-on",
                "none",
                "--db",
                str(Path(temporary) / "history.db"),
            )
        self.assertEqual(code, 0)

    def test_fail_on_critical_ignores_high(self):
        with tempfile.TemporaryDirectory() as temporary:
            code, _stdout, _stderr = run_cli(
                "scan",
                str(FIXTURES / "known-bad"),
                "--fail-on",
                "critical",
                "--db",
                str(Path(temporary) / "history.db"),
            )
        # known-bad contains CVE-level critical advisories, so it still fails.
        self.assertEqual(code, 2)

    def test_json_output(self):
        code, stdout, _stderr = run_cli("scan", str(FIXTURES / "clean"), "--format", "json", "--db", "none")
        self.assertEqual(code, 0)
        payload = json.loads(stdout)
        self.assertEqual(payload["counts"]["total"], 0)
        self.assertEqual(payload["gate"]["exit_code"], 0)
        self.assertEqual(payload["tool"], "mcp-sentinel")

    def test_json_output_never_leaks_secrets(self):
        code, stdout, _stderr = run_cli("scan", str(FIXTURES / "risky"), "--format", "json", "--db", "none")
        self.assertEqual(code, 2)
        self.assertNotIn("synthetic-local-only", stdout)
        self.assertNotIn("synthetic-local-only-credential", stdout)
        self.assertIn("…", stdout)

    def test_sarif_file_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            report = Path(temporary) / "report.sarif"
            code, stdout, _stderr = run_cli(
                "scan",
                str(FIXTURES / "risky"),
                "--format",
                "sarif",
                "--output",
                str(report),
                "--quiet",
                "--db",
                str(Path(temporary) / "history.db"),
            )
            self.assertEqual(code, 2)
            self.assertEqual(stdout, "")
            payload = json.loads(report.read_text(encoding="utf-8"))
            self.assertEqual(payload["version"], "2.1.0")
            self.assertGreater(len(payload["runs"][0]["results"]), 0)

    def test_quiet_table_has_no_stdout(self):
        with tempfile.TemporaryDirectory() as temporary:
            code, stdout, _stderr = run_cli(
                "scan",
                str(FIXTURES / "clean"),
                "--quiet",
                "--db",
                str(Path(temporary) / "history.db"),
            )
        self.assertEqual(code, 0)
        self.assertEqual(stdout, "")

    def test_invalid_config_returns_error(self):
        with tempfile.TemporaryDirectory() as temporary:
            broken = Path(temporary) / "mcp.json"
            broken.write_text("{", encoding="utf-8")
            code, _stdout, stderr = run_cli("scan", str(broken), "--db", "none")
        self.assertEqual(code, 1)
        self.assertIn("invalid JSON", stderr)


class LockAndVerifyCommandTests(unittest.TestCase):
    def test_lock_and_verify_flow(self):
        with tempfile.TemporaryDirectory() as temporary:
            lockfile = Path(temporary) / "mcp.lock.json"
            code, stdout, _stderr = run_cli(
                "lock", str(FIXTURES / "drift" / "baseline.json"), "--lockfile", str(lockfile)
            )
            self.assertEqual(code, 0)
            self.assertIn("Lockfile written", stdout)
            self.assertTrue(lockfile.exists())

            code, stdout, _stderr = run_cli(
                "verify", str(FIXTURES / "drift" / "baseline.json"), "--lockfile", str(lockfile)
            )
            self.assertEqual(code, 0)
            self.assertIn("CLEAN", stdout)

            code, stdout, _stderr = run_cli(
                "verify",
                str(FIXTURES / "drift" / "tampered.json"),
                "--lockfile",
                str(lockfile),
                "--no-color",
            )
            self.assertEqual(code, 2)
            self.assertIn("DRIFT DETECTED", stdout)
            self.assertIn("tool_modified", stdout)

    def test_verify_json(self):
        with tempfile.TemporaryDirectory() as temporary:
            lockfile = Path(temporary) / "mcp.lock.json"
            run_cli("lock", str(FIXTURES / "drift" / "baseline.json"), "--lockfile", str(lockfile))
            code, stdout, _stderr = run_cli(
                "verify",
                str(FIXTURES / "drift" / "tampered.json"),
                "--lockfile",
                str(lockfile),
                "--format",
                "json",
            )
        self.assertEqual(code, 2)
        payload = json.loads(stdout)
        self.assertFalse(payload["ok"])
        self.assertTrue(payload["drift"])

    def test_verify_missing_lockfile(self):
        code, _stdout, stderr = run_cli(
            "verify", str(FIXTURES / "drift" / "baseline.json"), "--lockfile", "/tmp/nope.lock.json"
        )
        self.assertEqual(code, 1)
        self.assertIn("lockfile not found", stderr)


class AuxiliaryCommandTests(unittest.TestCase):
    def test_rules_command(self):
        code, stdout, _stderr = run_cli("rules", "--format", "json")
        self.assertEqual(code, 0)
        catalog = json.loads(stdout)
        ids = {rule["id"] for rule in catalog}
        self.assertIn("MCP001", ids)
        self.assertIn("MCP030", ids)
        self.assertIn("MCP900", ids)

    def test_history_command(self):
        with tempfile.TemporaryDirectory() as temporary:
            database = Path(temporary) / "history.db"
            run_cli("scan", str(FIXTURES / "clean"), "--db", str(database), "--quiet")
            code, stdout, _stderr = run_cli("history", "--db", str(database), "--json")
            self.assertEqual(code, 0)
            scans = json.loads(stdout)
            self.assertEqual(len(scans), 1)
            self.assertEqual(scans[0]["total"], 0)
            self.assertEqual(scans[0]["exit_code"], 0)

    def test_version_command(self):
        code, stdout, _stderr = run_cli("version")
        self.assertEqual(code, 0)
        self.assertIn("0.1.0", stdout)


if __name__ == "__main__":
    unittest.main()
