"""Option-set rule tests."""

from __future__ import annotations

import unittest

from tests.support import clean_question, findings_for, has_rule, lint_questions


class OptionRuleTests(unittest.TestCase):
    def test_ql201_duplicate_options_case_insensitive(self):
        result = lint_questions(
            [clean_question(options=["Mars", "mars", "Jupiter", "Mercury"])]
        )
        finding = findings_for(result, "QL201")[0]
        self.assertEqual(finding.severity, "error")
        self.assertIn("A and B", finding.message)

    def test_ql202_option_containment(self):
        result = lint_questions(
            [
                clean_question(
                    options=["Mars", "Mars, the red planet", "Venus", "Mercury"]
                )
            ]
        )
        finding = findings_for(result, "QL202")[0]
        self.assertEqual(finding.severity, "warning")
        self.assertIn("contained", finding.message.lower())

    def test_ql203_implausible_distractors(self):
        question = clean_question(
            stem="Which layer of the atmosphere contains the ozone that absorbs ultraviolet radiation?",
            options=[
                "Stratospheric ozone absorption",
                "A copper trumpet",
                "The month of March",
                "A sour lemon",
            ],
            answer="A",
            explanation="A is correct because ozone absorbs ultraviolet radiation.",
            bloom="remember",
            grade=7,
        )
        result = lint_questions([question])
        finding = findings_for(result, "QL203")[0]
        self.assertIn("3 of 3", finding.message)
        self.assertIn("off_topic_options", [label for label, _ in finding.evidence])

    def test_ql203_guard_when_key_shares_no_stem_vocabulary(self):
        question = clean_question(
            stem="Which layer of the atmosphere contains the ozone that absorbs ultraviolet radiation?",
            options=["Stratosphere", "Troposphere", "Mesosphere", "Thermosphere"],
            answer="A",
            explanation="A is correct because the stratosphere contains ozone.",
        )
        result = lint_questions([question])
        self.assertFalse(has_rule(result, "QL203"))

    def test_ql204_length_cue(self):
        question = clean_question(
            stem="Which tool measures temperature?",
            options=["A laboratory thermometer", "Ruler", "Scale", "Clock"],
            answer="A",
            explanation="A is correct because a thermometer measures temperature.",
        )
        result = lint_questions([question])
        finding = findings_for(result, "QL204")[0]
        self.assertEqual(finding.severity, "warning")
        self.assertIn("longer than", finding.message)

    def test_ql204_not_triggered_without_absolute_gap(self):
        question = clean_question(
            stem="Which tool measures temperature?",
            options=["Thermometer", "Ruler", "Scale", "Clock"],
            answer="A",
            explanation="A is correct because a thermometer measures temperature.",
        )
        result = lint_questions([question])
        self.assertFalse(has_rule(result, "QL204"))

    def test_ql205_too_few_options(self):
        question = clean_question(
            stem="Which colour is the sky on a clear day?",
            options=["Blue", "Green"],
            answer="A",
        )
        result = lint_questions([question])
        finding = findings_for(result, "QL205")[0]
        self.assertIn("2 options", finding.message)

    def test_ql205_true_false_needs_two_options(self):
        question = {
            "id": "Q1",
            "type": "true_false",
            "stem": "The Sun is a star.",
            "options": ["True", "False", "Maybe"],
            "answer": "A",
        }
        result = lint_questions([question])
        finding = findings_for(result, "QL205")[0]
        self.assertIn("exactly 2", finding.message)

    def test_ql206_meta_option(self):
        question = clean_question(
            options=["Mars", "Venus", "Jupiter", "Mercury", "All of the above"]
        )
        result = lint_questions([question])
        finding = findings_for(result, "QL206")[0]
        self.assertEqual(finding.severity, "info")
        self.assertIn("meta-option", finding.message)

    def test_ql207_empty_option(self):
        result = lint_questions(
            [clean_question(options=["Mars", "", "Jupiter", "Mercury"])]
        )
        finding = findings_for(result, "QL207")[0]
        self.assertEqual(finding.severity, "error")
        self.assertIn("B is empty", finding.message)

    def test_clean_option_set_has_no_option_findings(self):
        result = lint_questions([clean_question()])
        for rule_id in ("QL201", "QL202", "QL203", "QL204", "QL205", "QL206", "QL207"):
            self.assertFalse(has_rule(result, rule_id), rule_id)


if __name__ == "__main__":
    unittest.main()
