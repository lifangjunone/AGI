"""Stem-clarity and Bloom-consistency rule tests."""

from __future__ import annotations

import unittest

from tests.support import clean_question, findings_for, has_rule, lint_questions


class StemRuleTests(unittest.TestCase):
    def test_ql301_double_negation(self):
        question = clean_question(
            stem="Which of the following is not a reason that scientists did not accept the model?",
            explanation="A is correct because the model was accepted later.",
        )
        result = lint_questions([question])
        finding = findings_for(result, "QL301")[0]
        self.assertEqual(finding.severity, "warning")
        self.assertIn("2 negation cues", finding.message)

    def test_single_negation_is_fine(self):
        question = clean_question(stem="Which of the following is not a noble gas?")
        result = lint_questions([question])
        self.assertFalse(has_rule(result, "QL301"))

    def test_not_only_is_not_counted(self):
        question = clean_question(stem="Not only plants but also animals need oxygen. Which gas is used?")
        result = lint_questions([question])
        self.assertFalse(has_rule(result, "QL301"))

    def test_ql302_vague_quantifier(self):
        question = clean_question(
            stem="Many students often think that the capital of France is which city?",
            explanation="A is correct because Paris is the capital of France.",
        )
        result = lint_questions([question])
        finding = findings_for(result, "QL302")[0]
        self.assertEqual(finding.severity, "info")
        self.assertIn("Many students", finding.message)

    def test_ql303_underspecified_stem(self):
        question = clean_question(
            stem="Temperature units",
            options=["Celsius", "Fahrenheit", "Kelvin"],
            answer="A",
        )
        result = lint_questions([question])
        finding = findings_for(result, "QL303")[0]
        self.assertEqual(finding.severity, "warning")
        self.assertIn("2 words", finding.message)

    def test_ql303_instruction_is_exempt(self):
        question = clean_question(
            stem="Choose the sentence that uses the semicolon correctly.",
            options=[
                "I wanted to go; but it was raining.",
                "I wanted to go, it was raining.",
                "I wanted to go; it was raining.",
                "I wanted to go and it was raining.",
            ],
            answer="C",
        )
        result = lint_questions([question])
        self.assertFalse(has_rule(result, "QL303"))

    def test_ql303_true_false_statement_is_exempt(self):
        question = {
            "id": "Q1",
            "type": "true_false",
            "stem": "The Sun is a star.",
            "answer": True,
            "explanation": "The Sun is a star.",
        }
        result = lint_questions([question])
        self.assertFalse(has_rule(result, "QL303"))

    def test_ql304_dangling_reference(self):
        question = clean_question(
            stem="According to the above, which statement is correct?",
            explanation="A is correct because water freezes at zero degrees Celsius.",
        )
        result = lint_questions([question])
        finding = findings_for(result, "QL304")[0]
        self.assertIn("external context", finding.message)

    def test_ql304_standard_mcq_phrase_is_fine(self):
        question = clean_question(stem="Which of the following is a prime number?")
        result = lint_questions([question])
        self.assertFalse(has_rule(result, "QL304"))


class BloomRuleTests(unittest.TestCase):
    def test_ql401_evaluation_stem_tagged_remember(self):
        question = clean_question(
            stem="Evaluate which instrument is best for measuring temperature and justify your choice.",
            options=["Thermometer", "Ruler", "Scale", "Clock"],
            answer="A",
            bloom="remember",
            explanation="A is correct because a thermometer measures temperature.",
        )
        result = lint_questions([question])
        finding = findings_for(result, "QL401")[0]
        self.assertEqual(finding.severity, "warning")
        self.assertIn("evaluate", finding.message)
        self.assertIn("gap 4", finding.message)

    def test_ql401_higher_order_tag_with_recall_stem(self):
        result = lint_questions([clean_question(bloom="evaluate")])
        self.assertTrue(has_rule(result, "QL401"))

    def test_ql401_low_confidence_does_not_contradict_apply(self):
        question = clean_question(
            stem="Which instrument measures temperature?",
            options=["Thermometer", "Ruler", "Scale", "Clock"],
            answer="A",
            bloom="apply",
            explanation="A is correct because a thermometer measures temperature.",
        )
        result = lint_questions([question])
        self.assertFalse(has_rule(result, "QL401"))

    def test_ql401_matching_directive_is_fine(self):
        question = clean_question(
            stem="Evaluate which instrument is best and justify your choice.",
            options=["Thermometer", "Ruler", "Scale", "Clock"],
            answer="A",
            bloom="evaluate",
            explanation="A is correct because a thermometer measures temperature.",
        )
        result = lint_questions([question])
        self.assertFalse(has_rule(result, "QL401"))

    def test_ql402_unknown_bloom_level(self):
        result = lint_questions([clean_question(bloom="mastery")])
        finding = findings_for(result, "QL402")[0]
        self.assertEqual(finding.severity, "warning")
        self.assertIn("mastery", finding.message)

    def test_ql402_alias_is_accepted(self):
        result = lint_questions([clean_question(bloom="application")])
        self.assertFalse(has_rule(result, "QL402"))
        self.assertFalse(has_rule(result, "QL401"))


if __name__ == "__main__":
    unittest.main()
