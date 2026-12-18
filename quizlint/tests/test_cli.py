"""End-to-end CLI tests (subprocess, no network)."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.support import EXAMPLES, ROOT


def run(*args, stdin=None):
    return subprocess.run(
        [sys.executable, "-m", "quizlint", *args],
        cwd=str(ROOT),
        input=stdin,
        capture_output=True,
        text=True,
        timeout=60,
    )


class CatalogueCommandTests(unittest.TestCase):
    def test_version(self):
        completed = run("--version")
        self.assertEqual(completed.returncode, 0)
        self.assertIn("QuizLint 1.0.0", completed.stdout)

    def test_rules_table(self):
        completed = run("rules")
        self.assertEqual(completed.returncode, 0)
        self.assertIn("QL401", completed.stdout)
        self.assertIn("30 rules", completed.stdout)

    def test_rules_json(self):
        completed = run("rules", "--json")
        self.assertEqual(completed.returncode, 0)
        payload = json.loads(completed.stdout)
        self.assertEqual(len(payload), 30)
        self.assertTrue(all(item["rationale"] for item in payload))

    def test_rules_category_filter(self):
        completed = run("rules", "--category", "stem")
        payload = json.loads(run("rules", "--json", "--category", "stem").stdout)
        self.assertEqual(len(payload), 4)
        self.assertEqual(completed.returncode, 0)
        self.assertIn("QL301", completed.stdout)

    def test_unknown_category(self):
        completed = run("rules", "--category", "nope")
        self.assertEqual(completed.returncode, 2)


class LintCommandTests(unittest.TestCase):
    def test_clean_bank_exits_zero(self):
        completed = run("lint", str(EXAMPLES / "clean_bank.json"))
        self.assertEqual(completed.returncode, 0)
        self.assertIn("Score 100.0/100", completed.stdout)
        self.assertIn("No findings", completed.stdout)
        self.assertNotIn("\x1b[", completed.stdout)

    def test_defective_bank_exits_one(self):
        completed = run("lint", str(EXAMPLES / "defective_bank.json"))
        self.assertEqual(completed.returncode, 1)
        self.assertIn("QL101", completed.stdout)
        self.assertIn("Quality gate: FAIL", completed.stdout)

    def test_fail_on_none(self):
        completed = run("lint", str(EXAMPLES / "defective_bank.json"), "--fail-on", "none")
        self.assertEqual(completed.returncode, 0)

    def test_fail_on_warning(self):
        completed = run("lint", str(EXAMPLES / "defective_bank.json"), "--fail-on", "warning")
        self.assertEqual(completed.returncode, 1)

    def test_colour_flags(self):
        coloured = run("lint", str(EXAMPLES / "defective_bank.json"), "--color", "always", "--fail-on", "none")
        self.assertIn("\x1b[", coloured.stdout)
        plain = run("lint", str(EXAMPLES / "defective_bank.json"), "--color", "always", "--no-color", "--fail-on", "none")
        self.assertNotIn("\x1b[", plain.stdout)

    def test_json_output(self):
        completed = run(
            "lint", str(EXAMPLES / "defective_bank.json"), "--format", "json", "--fail-on", "none"
        )
        self.assertEqual(completed.returncode, 0)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["schema_version"], "1.0")
        self.assertEqual(payload["summary"]["findings"], 32)
        self.assertEqual(payload["bank"]["question_count"], 13)

    def test_json_file_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "report.json"
            completed = run(
                "lint",
                str(EXAMPLES / "defective_bank.json"),
                "--format",
                "json",
                "-o",
                str(target),
                "--fail-on",
                "none",
            )
            self.assertEqual(completed.returncode, 0)
            self.assertTrue(target.exists())
            self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["schema_version"], "1.0")
            self.assertIn("JSON report written", completed.stderr)

    def test_html_file_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "report.html"
            completed = run(
                "lint",
                str(EXAMPLES / "defective_bank.json"),
                "--format",
                "html",
                "-o",
                str(target),
                "--fail-on",
                "none",
            )
            self.assertEqual(completed.returncode, 0)
            self.assertTrue(target.exists())
            html = target.read_text(encoding="utf-8")
            self.assertTrue(html.startswith("<!doctype html>"))
            self.assertIn("finding-search", html)
            self.assertIn("HTML report written", completed.stderr)

    def test_html_default_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            bank = Path(tmp) / "bank.json"
            shutil.copy(EXAMPLES / "clean_bank.json", bank)
            completed = run("lint", str(bank), "--format", "html")
            self.assertEqual(completed.returncode, 0)
            expected = Path(tmp) / "bank.quizlint.html"
            self.assertTrue(expected.exists())
            self.assertIn("Ship-ready", expected.read_text(encoding="utf-8"))

    def test_html_stdin_requires_output(self):
        stdin = (EXAMPLES / "clean_bank.json").read_text(encoding="utf-8")
        completed = run("lint", "-", "--format", "html", stdin=stdin)
        self.assertEqual(completed.returncode, 2)
        self.assertIn("--output is required", completed.stderr)

    def test_stdin_json(self):
        stdin = (EXAMPLES / "clean_bank.json").read_text(encoding="utf-8")
        completed = run("lint", "-", "--format", "json", "--fail-on", "none", stdin=stdin)
        self.assertEqual(completed.returncode, 0)
        self.assertEqual(json.loads(completed.stdout)["bank"]["question_count"], 8)

    def test_terminal_file_output_is_plain(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "report.txt"
            completed = run(
                "lint",
                str(EXAMPLES / "defective_bank.json"),
                "-o",
                str(target),
                "--fail-on",
                "none",
            )
            self.assertEqual(completed.returncode, 0)
            self.assertNotIn("\x1b[", target.read_text(encoding="utf-8"))

    def test_quiet(self):
        completed = run("lint", str(EXAMPLES / "defective_bank.json"), "--quiet", "--fail-on", "none")
        self.assertEqual(completed.returncode, 0)
        self.assertEqual(len(completed.stdout.strip().splitlines()), 1)

    def test_disable_rule(self):
        completed = run(
            "lint",
            str(EXAMPLES / "defective_bank.json"),
            "--format",
            "json",
            "--disable",
            "QL101",
            "--fail-on",
            "none",
        )
        payload = json.loads(completed.stdout)
        self.assertNotIn("QL101", {item["rule_id"] for item in payload["findings"]})

    def test_ignore_question(self):
        completed = run(
            "lint",
            str(EXAMPLES / "defective_bank.json"),
            "--format",
            "json",
            "--ignore",
            "QL101:DEF-001",
            "--fail-on",
            "none",
        )
        payload = json.loads(completed.stdout)
        self.assertNotIn("QL101", {item["rule_id"] for item in payload["findings"]})

    def test_severity_override(self):
        completed = run(
            "lint",
            str(EXAMPLES / "defective_bank.json"),
            "--format",
            "json",
            "--severity",
            "QL601=error",
            "--fail-on",
            "none",
        )
        payload = json.loads(completed.stdout)
        finding = next(item for item in payload["findings"] if item["rule_id"] == "QL601")
        self.assertEqual(finding["severity"], "error")

    def test_param_override(self):
        completed = run(
            "lint",
            str(EXAMPLES / "clean_bank.json"),
            "--param",
            "QL502.max_grade_level=8",
            "--fail-on",
            "none",
        )
        self.assertEqual(completed.returncode, 0)

    def test_invalid_severity_value(self):
        completed = run("lint", str(EXAMPLES / "clean_bank.json"), "--severity", "QL601=critical")
        self.assertEqual(completed.returncode, 2)
        self.assertIn("configuration error", completed.stderr)

    def test_missing_bank(self):
        completed = run("lint", "/definitely/not/here.json")
        self.assertEqual(completed.returncode, 2)
        self.assertIn("cannot load bank", completed.stderr)


class ConfigCommandTests(unittest.TestCase):
    def test_default_config(self):
        completed = run("config")
        self.assertEqual(completed.returncode, 0)
        payload = json.loads(completed.stdout)
        self.assertEqual(len(payload["rules"]), 30)
        self.assertEqual(payload["scoring"]["error"], 12.0)

    def test_example_config(self):
        completed = run("config", "--config", str(EXAMPLES / "quizlint.config.json"))
        self.assertEqual(completed.returncode, 0)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["rules"]["QL502"]["severity"], "error")
        self.assertFalse(payload["rules"]["QL503"]["enabled"])
        self.assertEqual(payload["scoring"]["error"], 10.0)
        self.assertEqual(payload["ignore"][0]["question"], "DEF-005")

    def test_config_changes_lint(self):
        completed = run(
            "lint",
            str(EXAMPLES / "defective_bank.json"),
            "--config",
            str(EXAMPLES / "quizlint.config.json"),
            "--format",
            "json",
            "--fail-on",
            "none",
        )
        payload = json.loads(completed.stdout)
        rule_ids = {item["rule_id"] for item in payload["findings"]}
        self.assertNotIn("QL302", rule_ids)
        self.assertNotIn("QL503", rule_ids)
        self.assertNotIn("QL206", rule_ids)
        ql502 = [item for item in payload["findings"] if item["rule_id"] == "QL502"]
        self.assertTrue(ql502)
        self.assertEqual(ql502[0]["severity"], "error")

    def test_unknown_rule_in_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text('{"rules": {"QL999": {"severity": "error"}}}', encoding="utf-8")
            completed = run("config", "--config", str(path))
            self.assertEqual(completed.returncode, 2)
            self.assertIn("unknown rule", completed.stderr)


if __name__ == "__main__":
    unittest.main()
