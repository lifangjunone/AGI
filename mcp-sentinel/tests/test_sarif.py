from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from helpers import FIXTURES

from mcp_sentinel.models import Finding, ScanResult, Severity
from mcp_sentinel.rules import rule_catalog
from mcp_sentinel.sarif import to_sarif, write_sarif
from mcp_sentinel.scanner import scan


class SarifTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = scan([str(FIXTURES / "risky" / "claude_desktop_config.json"), str(FIXTURES / "poisoned")])
        cls.document = to_sarif(cls.result)

    def test_envelope(self):
        self.assertEqual(self.document["version"], "2.1.0")
        self.assertIn("sarif", self.document["$schema"])
        self.assertEqual(len(self.document["runs"]), 1)

    def test_driver_and_rule_catalog(self):
        driver = self.document["runs"][0]["tool"]["driver"]
        self.assertEqual(driver["name"], "MCP Sentinel")
        self.assertEqual(driver["version"], "0.1.0")
        ids = [rule["id"] for rule in driver["rules"]]
        self.assertEqual(ids, [rule.id for rule in rule_catalog()])
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn("MCP030", ids)

    def test_results_match_findings(self):
        results = self.document["runs"][0]["results"]
        self.assertEqual(len(results), len(self.result.findings))
        rules = self.document["runs"][0]["tool"]["driver"]["rules"]
        for result in results:
            self.assertEqual(rules[result["ruleIndex"]]["id"], result["ruleId"])
            self.assertIn(result["level"], {"error", "warning", "note"})

    def test_levels_follow_severity(self):
        results = self.document["runs"][0]["results"]
        for finding, result in zip(self.result.findings, results):
            self.assertEqual(result["level"], finding.severity.sarif_level)
            self.assertEqual(result["properties"]["severity"], finding.severity.value)

    def test_locations_are_relative(self):
        result = next(item for item in self.document["runs"][0]["results"] if item.get("locations"))
        location = result["locations"][0]["physicalLocation"]
        self.assertEqual(location["artifactLocation"]["uriBaseId"], "%SRCROOT%")
        self.assertFalse(location["artifactLocation"]["uri"].startswith("file:"))
        self.assertTrue(location["artifactLocation"]["uri"].startswith("fixtures/"))
        self.assertGreaterEqual(location["region"]["startLine"], 1)

    def test_informational_finding(self):
        result = ScanResult(
            findings=[Finding("MCP900", Severity.INFO, "probe failed", "timeout")],
            files=[],
            servers=[],
            config_digest="sha256:x",
        )
        document = to_sarif(result)
        entry = document["runs"][0]["results"][0]
        self.assertEqual(entry["level"], "note")
        self.assertEqual(entry["kind"], "informational")
        self.assertNotIn("locations", entry)

    def test_security_severity_property(self):
        rule = next(rule for rule in self.document["runs"][0]["tool"]["driver"]["rules"] if rule["id"] == "MCP030")
        self.assertEqual(rule["properties"]["security-severity"], "9.5")
        self.assertEqual(rule["defaultConfiguration"]["level"], "error")

    def test_write_sarif(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "out" / "report.sarif"
            write_sarif(self.result, path)
            payload = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(payload["version"], "2.1.0")
            self.assertTrue(path.read_text(encoding="utf-8").endswith("\n"))


if __name__ == "__main__":
    unittest.main()
