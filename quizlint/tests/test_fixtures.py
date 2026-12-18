"""Fixture-level regression tests: clean, corrected, YAML and defective banks."""

from __future__ import annotations

import unittest

from quizlint.registry import list_rules
from tests.support import EXAMPLES, lint_fixture, rule_ids


class CleanFixtureTests(unittest.TestCase):
    def test_clean_bank_is_spotless(self):
        result = lint_fixture("clean_bank.json")
        self.assertEqual(result.findings, [])
        self.assertEqual(result.score.value, 100.0)
        self.assertEqual(result.score.grade, "A")
        self.assertEqual(len(result.bank.questions), 8)
        self.assertEqual(result.summary["clean_questions"], 8)

    def test_yaml_bank_is_spotless(self):
        result = lint_fixture("illustrative_bank.yaml")
        self.assertEqual(result.findings, [])
        self.assertEqual(result.score.value, 100.0)
        self.assertEqual(result.bank.format, "yaml")
        self.assertEqual(len(result.bank.questions), 4)

    def test_fixed_bank_is_spotless(self):
        result = lint_fixture("defective_bank.fixed.json")
        self.assertEqual(result.findings, [])
        self.assertEqual(result.score.value, 100.0)
        self.assertEqual(len(result.bank.questions), 10)


class DefectiveFixtureTests(unittest.TestCase):
    def setUp(self):
        self.result = lint_fixture("defective_bank.json")

    def test_counts_and_score(self):
        self.assertEqual(len(self.result.bank.questions), 13)
        self.assertEqual(self.result.summary["by_severity"], {"error": 11, "warning": 17, "info": 4})
        self.assertEqual(self.result.summary["findings"], 32)
        self.assertEqual(self.result.score.value, 57.1)
        self.assertEqual(self.result.score.grade, "F")
        self.assertEqual(self.result.summary["clean_questions"], 0)

    def test_every_rule_fires_somewhere(self):
        expected = {spec.id for spec in list_rules()}
        actual = set(rule_ids(self.result))
        self.assertEqual(actual, expected)
        self.assertNotIn("QL000", actual)

    def test_rule_summary_matches_findings(self):
        total = sum(item.count for item in self.result.by_rule)
        self.assertEqual(total, len(self.result.findings))
        self.assertEqual(len(self.result.by_rule), 30)

    def test_specific_high_signal_findings(self):
        by_rule = {finding.rule_id: finding for finding in self.result.findings}
        self.assertEqual(by_rule["QL101"].question_id, "DEF-001")
        self.assertEqual(by_rule["QL102"].question_id, "DEF-002")
        self.assertEqual(by_rule["QL103"].question_id, "DEF-003")
        self.assertEqual(by_rule["QL501"].question_id, "DEF-007")
        self.assertEqual(by_rule["QL606"].question_id, "DEF-011")
        self.assertEqual(by_rule["QL607"].question_id, "DEF-012")

    def test_fixing_improves_score_dramatically(self):
        fixed = lint_fixture("defective_bank.fixed.json")
        self.assertGreater(fixed.score.value - self.result.score.value, 40.0)
        self.assertLess(len(fixed.findings), len(self.result.findings))


class FixtureFilesTests(unittest.TestCase):
    def test_expected_files_exist(self):
        for name in (
            "clean_bank.json",
            "defective_bank.json",
            "defective_bank.fixed.json",
            "illustrative_bank.yaml",
            "quizlint.config.json",
        ):
            self.assertTrue((EXAMPLES / name).is_file(), name)


if __name__ == "__main__":
    unittest.main()
