"""Answer-rule tests."""

from __future__ import annotations

import unittest

from tests.support import clean_question, findings_for, has_rule, lint_questions


class CleanBaselineTests(unittest.TestCase):
    def test_clean_question_has_no_findings(self):
        result = lint_questions([clean_question()])
        self.assertEqual(result.findings, [])
        self.assertEqual(result.score.value, 100.0)


class AnswerRuleTests(unittest.TestCase):
    def test_ql101_missing_answer(self):
        question = clean_question()
        question.pop("answer")
        result = lint_questions([question])
        self.assertTrue(has_rule(result, "QL101"))
        finding = findings_for(result, "QL101")[0]
        self.assertEqual(finding.severity, "error")
        self.assertIn("no answer key", finding.message.lower())

    def test_ql102_invalid_letter(self):
        result = lint_questions([clean_question(answer="E")])
        finding = findings_for(result, "QL102")[0]
        self.assertEqual(finding.severity, "error")
        self.assertIn("available_keys", [label for label, _ in finding.evidence])

    def test_ql102_unsupported_answer_type(self):
        result = lint_questions([clean_question(answer={"key": "A"})])
        self.assertTrue(has_rule(result, "QL102"))

    def test_ql103_text_mismatch_and_hint(self):
        result = lint_questions([clean_question(answer="Mars, a planet")])
        finding = findings_for(result, "QL103")[0]
        self.assertEqual(finding.severity, "error")
        self.assertIn("Closest option", finding.message)

    def test_ql104_multiple_keys_in_single_choice(self):
        result = lint_questions([clean_question(answer=["A", "B"])])
        finding = findings_for(result, "QL104")[0]
        self.assertIn("2 correct options", finding.message)
        self.assertIn("A, B", finding.message)

    def test_ql105_repeated_key(self):
        result = lint_questions(
            [clean_question(type="multiple_choice", answer=["A", "a"])]
        )
        finding = findings_for(result, "QL105")[0]
        self.assertEqual(finding.severity, "warning")
        self.assertIn("positions", finding.message)

    def test_multiple_choice_with_two_keys_is_fine(self):
        result = lint_questions([clean_question(type="multiple_choice", answer=["A", "B"])])
        self.assertFalse(has_rule(result, "QL104"))

    def test_numeric_and_text_answers_are_fine(self):
        for answer in (1, 0, 2, "Mars", "  mars. "):
            result = lint_questions([clean_question(answer=answer)])
            for rule_id in ("QL101", "QL102", "QL103"):
                self.assertFalse(has_rule(result, rule_id), (answer, rule_id))

    def test_true_false_boolean_is_fine(self):
        result = lint_questions(
            [{"id": "Q1", "type": "true_false", "stem": "The Sun is a star.", "answer": True}]
        )
        self.assertFalse(has_rule(result, "QL102"))


if __name__ == "__main__":
    unittest.main()
