"""Scoring and configuration tests."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from quizlint.config import (
    ConfigError,
    config_from_dict,
    default_config,
    load_config,
    parse_param_value,
)
from quizlint.registry import SEVERITIES, list_rules
from quizlint.scoring import compute_score, grade_for


def finding(severity):
    return SimpleNamespace(severity=severity)


class ScoringTests(unittest.TestCase):
    def test_clean_score(self):
        score = compute_score([], 10, {"error": 12, "warning": 5, "info": 1.5}, 40)
        self.assertEqual(score.value, 100.0)
        self.assertEqual(score.grade, "A")
        self.assertEqual(score.penalty, 0)

    def test_weighted_penalty(self):
        score = compute_score(
            [finding("error"), finding("warning")],
            10,
            {"error": 12, "warning": 5, "info": 1.5},
            40,
        )
        self.assertEqual(score.penalty, 17)
        self.assertEqual(score.budget, 400)
        self.assertEqual(score.value, 95.8)
        self.assertEqual(score.grade, "A")

    def test_score_clamps_to_zero(self):
        score = compute_score([finding("error")] * 100, 1, {"error": 12, "warning": 5, "info": 1.5}, 40)
        self.assertEqual(score.value, 0.0)
        self.assertEqual(score.grade, "F")

    def test_grade_bands(self):
        self.assertEqual(grade_for(90), "A")
        self.assertEqual(grade_for(80), "B")
        self.assertEqual(grade_for(70), "C")
        self.assertEqual(grade_for(60), "D")
        self.assertEqual(grade_for(59.9), "F")

    def test_zero_budget(self):
        score = compute_score([], 1, {"error": 12, "warning": 5, "info": 1.5}, 0)
        self.assertEqual(score.value, 0.0)


class RegistryTests(unittest.TestCase):
    def test_catalogue_is_complete(self):
        specs = list_rules()
        self.assertEqual(len(specs), 30)
        ids = [spec.id for spec in specs]
        self.assertEqual(len(ids), len(set(ids)))
        for spec in specs:
            self.assertRegex(spec.id, r"^QL\d{3}$")
            self.assertIn(spec.default_severity, SEVERITIES)
            self.assertTrue(spec.summary)
            self.assertTrue(spec.rationale)
            self.assertTrue(spec.category)
            json.dumps(spec.params)

    def test_all_expected_categories_present(self):
        categories = {spec.category for spec in list_rules()}
        self.assertEqual(
            categories,
            {"structure", "answer", "options", "stem", "bloom", "accessibility", "metadata"},
        )


class DefaultConfigTests(unittest.TestCase):
    def test_defaults(self):
        config = default_config()
        self.assertEqual(len(config.rules), 30)
        self.assertEqual(config.weights["error"], 12.0)
        self.assertEqual(config.budget_per_question, 40.0)
        self.assertTrue(all(settings.enabled for settings in config.rules.values()))
        self.assertEqual(config.rules["QL502"].params["max_grade_level"], 12.0)
        self.assertEqual(config.rules["QL503"].params["min_words"], 15)

    def test_to_dict_is_serialisable(self):
        payload = default_config().to_dict()
        json.dumps(payload)
        self.assertIn("scoring", payload)
        self.assertIn("QL101", payload["rules"])


class ConfigValidationTests(unittest.TestCase):
    def test_overrides(self):
        config = config_from_dict(
            {
                "version": 1,
                "scoring": {"error": 10, "warning": 4, "info": 1, "budget_per_question": 50},
                "rules": {
                    "QL601": {"severity": "error"},
                    "QL302": {"enabled": False},
                    "QL502": {"params": {"max_grade_level": 9}},
                },
                "ignore": [{"rule": "QL206", "question": "Q1"}, "QL601:Q2"],
            }
        )
        self.assertEqual(config.rules["QL601"].severity, "error")
        self.assertEqual(config.rules["QL302"].severity, "off")
        self.assertEqual(config.rules["QL502"].params["max_grade_level"], 9.0)
        self.assertEqual(config.budget_per_question, 50.0)
        self.assertTrue(config.is_ignored("QL206", "Q1"))
        self.assertTrue(config.is_ignored("QL601", "Q2"))
        self.assertFalse(config.is_ignored("QL206", "Q2"))

    def test_enabled_true_restores_default(self):
        config = config_from_dict({"rules": {"QL601": {"enabled": False}}})
        self.assertEqual(config.rules["QL601"].severity, "off")
        config = config_from_dict({"rules": {"QL601": {"enabled": True}}})
        self.assertEqual(config.rules["QL601"].severity, "warning")

    def test_invalid_configs(self):
        cases = [
            {"rules": {"QL999": {"severity": "error"}}},
            {"rules": {"QL601": {"severity": "critical"}}},
            {"rules": {"QL601": {"params": {"nope": 1}}}},
            {"rules": {"QL601": {"bogus": 1}}},
            {"unknown": 1},
            {"scoring": {"error": -1}},
            {"scoring": {"budget_per_question": 0}},
            {"scoring": {"bogus": 1}},
            {"ignore": [{"rule": "QL999"}]},
            {"ignore": [{"rule": "QL601", "question": 3}]},
            {"rules": {"QL601": {"enabled": "no"}}},
            {"rules": {"QL601": {"params": {"min_chars": "abc"}}}},
        ]
        for payload in cases:
            with self.subTest(payload=payload), self.assertRaises(ConfigError):
                config_from_dict(payload)

    def test_non_object_config(self):
        with self.assertRaises(ConfigError):
            config_from_dict([])


class ConfigFileTests(unittest.TestCase):
    def test_load_json_and_yaml(self):
        with tempfile.TemporaryDirectory() as tmp:
            json_path = Path(tmp) / "config.json"
            json_path.write_text(
                json.dumps({"rules": {"QL601": {"severity": "info"}}}), encoding="utf-8"
            )
            self.assertEqual(load_config(str(json_path)).rules["QL601"].severity, "info")

            yaml_path = Path(tmp) / "config.yaml"
            yaml_path.write_text(
                "rules:\n  QL502:\n    params:\n      max_grade_level: 8\n",
                encoding="utf-8",
            )
            self.assertEqual(load_config(str(yaml_path)).rules["QL502"].params["max_grade_level"], 8.0)

    def test_missing_and_broken_config(self):
        with self.assertRaises(ConfigError):
            load_config("/definitely/not/here.json")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text("{", encoding="utf-8")
            with self.assertRaises(ConfigError):
                load_config(str(path))
            empty = Path(tmp) / "empty.json"
            empty.write_text("", encoding="utf-8")
            with self.assertRaises(ConfigError):
                load_config(str(empty))


class CliOverrideTests(unittest.TestCase):
    def test_with_overrides(self):
        config = default_config().with_overrides(
            disable=["QL302"],
            severity={"QL601": "error"},
            params=[("QL502", "max_grade_level", 9)],
            ignore=[("QL206", "Q1")],
        )
        self.assertEqual(config.rules["QL302"].severity, "off")
        self.assertEqual(config.rules["QL601"].severity, "error")
        self.assertEqual(config.rules["QL502"].params["max_grade_level"], 9.0)
        self.assertTrue(config.is_ignored("QL206", "Q1"))
        self.assertIn("CLI overrides", config.source)

    def test_unknown_overrides(self):
        config = default_config()
        with self.assertRaises(ConfigError):
            config.with_overrides(disable=["QL999"])
        with self.assertRaises(ConfigError):
            config.with_overrides(severity={"QL999": "error"})
        with self.assertRaises(ConfigError):
            config.with_overrides(params=[("QL502", "nope", 1)])
        with self.assertRaises(ConfigError):
            config.with_overrides(ignore=[("QL999", "Q1")])

    def test_parse_param_value(self):
        self.assertIs(parse_param_value("true", True), True)
        self.assertEqual(parse_param_value("8", 12.0), 8.0)
        self.assertEqual(parse_param_value("8.5", 1.0), 8.5)
        self.assertEqual(parse_param_value("3", 5), 3)
        self.assertEqual(parse_param_value("a,b", ["x"]), ["a", "b"])
        with self.assertRaises(ConfigError):
            parse_param_value("abc", 1)


if __name__ == "__main__":
    unittest.main()
