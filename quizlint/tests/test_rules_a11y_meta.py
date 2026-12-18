"""Accessibility and metadata rule tests."""

from __future__ import annotations

import unittest

from tests.support import clean_question, findings_for, has_rule, lint_questions

DENSE_STEM = (
    "Notwithstanding the considerable heterogeneity characterizing contemporary atmospheric "
    "stratification, anthropogenic amplification of radiative forcing constitutes the "
    "predominant mechanism underlying observed meteorological perturbations, and the layer "
    "that contains the ozone absorbing ultraviolet radiation is which of the following?"
)


class AccessibilityRuleTests(unittest.TestCase):
    def test_ql501_missing_alt_in_image_object(self):
        result = lint_questions([clean_question(image={"src": "assets/mars.png"})])
        finding = findings_for(result, "QL501")[0]
        self.assertEqual(finding.severity, "error")
        self.assertIn("assets/mars.png", finding.message)

    def test_ql501_empty_markdown_alt(self):
        result = lint_questions(
            [clean_question(stem="Look at ![](assets/mars.png). Which planet is red?")]
        )
        self.assertTrue(has_rule(result, "QL501"))

    def test_ql501_html_img_without_alt(self):
        result = lint_questions(
            [clean_question(stem='<img src="assets/mars.png"> Which planet is red?')]
        )
        self.assertTrue(has_rule(result, "QL501"))

    def test_ql504_generic_alt(self):
        result = lint_questions(
            [clean_question(image={"src": "assets/mars.png", "alt": "picture"})]
        )
        self.assertTrue(has_rule(result, "QL504"))
        self.assertFalse(has_rule(result, "QL501"))
        finding = findings_for(result, "QL504")[0]
        self.assertEqual(finding.severity, "info")

    def test_descriptive_alt_is_clean(self):
        result = lint_questions(
            [
                clean_question(
                    image={
                        "src": "assets/mars.png",
                        "alt": "Mars appearing as a red disc with polar ice caps",
                    }
                )
            ]
        )
        self.assertFalse(has_rule(result, "QL501"))
        self.assertFalse(has_rule(result, "QL504"))

    def test_ql502_dense_stem(self):
        question = clean_question(
            stem=DENSE_STEM,
            options=["Stratosphere", "Troposphere", "Mesosphere", "Thermosphere"],
            answer="A",
            explanation="A is correct because the stratosphere contains ozone.",
        )
        result = lint_questions([question])
        finding = findings_for(result, "QL502")[0]
        self.assertEqual(finding.severity, "warning")
        self.assertIn("Reading difficulty", finding.message)

    def test_ql502_skips_short_stems(self):
        result = lint_questions([clean_question()])
        self.assertFalse(has_rule(result, "QL502"))

    def test_ql503_target_grade_mismatch(self):
        question = clean_question(
            stem="Evaluate which instrument is most useful for measuring the temperature of a liquid, and justify your choice.",
            options=["Thermometer", "Ruler", "Scale", "Clock"],
            answer="A",
            grade=2,
            bloom="remember",
            explanation="A is correct because a thermometer measures temperature.",
        )
        result = lint_questions([question])
        self.assertTrue(has_rule(result, "QL503"))

    def test_ql503_within_gap(self):
        question = clean_question(
            stem="Evaluate which instrument is most useful for measuring the temperature of a liquid, and justify your choice.",
            options=["Thermometer", "Ruler", "Scale", "Clock"],
            answer="A",
            grade=10,
            bloom="remember",
            explanation="A is correct because a thermometer measures temperature.",
        )
        result = lint_questions([question])
        self.assertFalse(has_rule(result, "QL503"))

    def test_readability_skipped_for_non_english(self):
        question = clean_question(
            stem=DENSE_STEM,
            options=["Stratosphere", "Troposphere", "Mesosphere", "Thermosphere"],
            answer="A",
            grade=2,
            explanation="A is correct because the stratosphere contains ozone.",
        )
        result = lint_questions([question], language="zh")
        self.assertFalse(has_rule(result, "QL502"))
        self.assertFalse(has_rule(result, "QL503"))


class MetadataRuleTests(unittest.TestCase):
    def test_ql601_missing_explanation(self):
        question = clean_question()
        question.pop("explanation")
        result = lint_questions([question])
        finding = findings_for(result, "QL601")[0]
        self.assertEqual(finding.severity, "warning")

    def test_ql602_explanation_names_other_option(self):
        result = lint_questions([clean_question(explanation="Option C is correct.")])
        finding = findings_for(result, "QL602")[0]
        self.assertEqual(finding.severity, "error")
        self.assertIn("C", finding.message)

    def test_ql602_second_pattern(self):
        result = lint_questions([clean_question(explanation="C is the correct answer.")])
        self.assertTrue(has_rule(result, "QL602"))

    def test_ql602_discussing_a_distractor_is_fine(self):
        question = clean_question(
            explanation="Option C is incorrect because ice floats. A is correct."
        )
        result = lint_questions([question])
        self.assertFalse(has_rule(result, "QL602"))

    def test_ql603_brief_explanation(self):
        result = lint_questions([clean_question(explanation="Because.")])
        finding = findings_for(result, "QL603")[0]
        self.assertEqual(finding.severity, "info")

    def test_ql604_missing_id(self):
        question = clean_question()
        question.pop("id")
        result = lint_questions([question])
        finding = findings_for(result, "QL604")[0]
        self.assertEqual(finding.severity, "warning")
        self.assertEqual(finding.question_id, "Q1")

    def test_ql605_duplicate_id(self):
        first = clean_question(id="Q1", stem="Which planet is known as the Red Planet?")
        second = clean_question(
            id="Q1",
            stem="Which gas do plants absorb during photosynthesis?",
            options=["Carbon dioxide", "Oxygen", "Nitrogen", "Hydrogen"],
            answer="A",
            explanation="A is correct because plants absorb carbon dioxide.",
        )
        result = lint_questions([first, second])
        findings = findings_for(result, "QL605")
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].question_index, 2)

    def test_ql606_duplicate_stem(self):
        first = clean_question(id="Q1")
        second = clean_question(id="Q2", stem="  which planet is known as the red planet?  ")
        result = lint_questions([first, second])
        finding = findings_for(result, "QL606")[0]
        self.assertEqual(finding.question_index, 2)

    def test_ql607_near_duplicate_stem(self):
        first = clean_question(
            id="Q1",
            stem="Which of the following statements about the water cycle, evaporation and precipitation in the natural environment is correct?",
        )
        second = clean_question(
            id="Q2",
            stem="Which of the following statements about the water cycle, condensation and precipitation in the natural environment is correct?",
        )
        result = lint_questions([first, second])
        finding = findings_for(result, "QL607")[0]
        self.assertEqual(finding.severity, "warning")
        self.assertIn("similarity", [label for label, _ in finding.evidence])

    def test_exact_duplicate_is_not_also_near_duplicate(self):
        result = lint_questions([clean_question(id="Q1"), clean_question(id="Q2")])
        self.assertTrue(has_rule(result, "QL606"))
        self.assertFalse(has_rule(result, "QL607"))


if __name__ == "__main__":
    unittest.main()
