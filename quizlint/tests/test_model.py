"""Normalisation tests: answer keys, options, types, images and Bloom tags."""

from __future__ import annotations

import unittest

from quizlint.model import BankFormatError, normalize_bank, option_keys


def normalize(question, **bank_fields):
    data = {"title": "T", "questions": [question]}
    data.update(bank_fields)
    return normalize_bank(data, "test.json", "json").questions[0]


def base(**overrides):
    question = {
        "id": "Q1",
        "type": "single_choice",
        "stem": "Which planet is known as the Red Planet?",
        "options": ["Mars", "Venus", "Jupiter", "Mercury"],
        "answer": "A",
    }
    question.update(overrides)
    return question


class AnswerResolutionTests(unittest.TestCase):
    def test_letter_and_letter_list(self):
        self.assertEqual(normalize(base()).answer_keys, ["A"])
        question = normalize(base(type="multiple_choice", answer="A, C"))
        self.assertEqual(question.answer_keys, ["A", "C"])
        self.assertEqual(question.answer_texts, ["Mars", "Jupiter"])

    def test_numeric_indexes(self):
        self.assertEqual(normalize(base(answer=1)).answer_keys, ["A"])
        self.assertEqual(normalize(base(answer=0)).answer_keys, ["A"])
        self.assertEqual(normalize(base(answer=2)).answer_keys, ["B"])
        invalid = normalize(base(answer=9))
        self.assertEqual(invalid.answer_unresolved, "invalid_key")

    def test_answer_text_matching(self):
        question = normalize(base(answer="  mars. "))
        self.assertEqual(question.answer_unresolved, None)
        self.assertEqual(question.answer_keys, ["A"])
        mismatch = normalize(base(answer="Mars, a planet"))
        self.assertEqual(mismatch.answer_unresolved, "text_mismatch")
        self.assertIn("Closest option", mismatch.answer_detail)

    def test_invalid_letter(self):
        question = normalize(base(answer="E"))
        self.assertEqual(question.answer_unresolved, "invalid_key")
        self.assertIn("A, B, C, D", question.answer_detail)

    def test_boolean_true_false(self):
        question = normalize(
            {"id": "Q1", "type": "true_false", "stem": "The Sun is a star.", "answer": True}
        )
        self.assertEqual([option.text for option in question.options], ["True", "False"])
        self.assertEqual(question.answer_keys, ["A"])
        self.assertEqual(question.answer_texts, ["True"])

    def test_short_answer_text_is_accepted(self):
        question = normalize(
            {
                "id": "Q1",
                "type": "short_answer",
                "stem": "Explain conduction.",
                "answer": "Heat moves through a material.",
            }
        )
        self.assertIsNone(question.answer_unresolved)
        self.assertEqual(question.answer_texts, ["Heat moves through a material."])

    def test_missing_and_empty_answers(self):
        self.assertEqual(normalize(base(answer=None)).answer_unresolved, "missing")
        self.assertEqual(normalize(base(answer=[])).answer_unresolved, "missing")
        self.assertEqual(normalize(base(answer="")).answer_unresolved, "missing")


class OptionNormalisationTests(unittest.TestCase):
    def test_mapping_and_object_options(self):
        question = normalize(base(options={"A": "Mars", "B": "Venus", "C": "Earth"}))
        self.assertEqual([option.key for option in question.options], ["A", "B", "C"])
        self.assertEqual(question.options[1].text, "Venus")

        question = normalize(
            base(
                options=[
                    {"key": "B", "text": "Blue"},
                    {"text": "Green"},
                    {"key": "A", "text": "Red"},
                ],
                answer="A",
            )
        )
        self.assertEqual([option.key for option in question.options], ["B", "C", "A"])
        self.assertEqual(question.answer_keys, ["A"])
        self.assertEqual(question.answer_texts, ["Red"])

    def test_option_keys_beyond_z(self):
        keys = option_keys(28)
        self.assertEqual(keys[:3], ["A", "B", "C"])
        self.assertEqual(keys[26], "A1")
        self.assertEqual(keys[27], "B1")

    def test_invalid_options_type_is_malformed(self):
        question = normalize(base(options="A,B,C"))
        self.assertIsNotNone(question.malformed)
        self.assertIn("options", question.malformed)


class TypeAndBloomTests(unittest.TestCase):
    def test_type_aliases_and_inference(self):
        self.assertEqual(normalize(base(type="mcq")).type, "single_choice")
        self.assertEqual(normalize(base(type=None, answer=["A", "B"])).type, "multiple_choice")
        self.assertEqual(
            normalize({"id": "Q", "stem": "Explain this.", "answer": "Because."}).type,
            "short_answer",
        )

    def test_bloom_aliases(self):
        self.assertEqual(normalize(base(bloom="application")).bloom, "apply")
        self.assertFalse(normalize(base(bloom="application")).bloom_invalid)
        invalid = normalize(base(bloom="mastery"))
        self.assertTrue(invalid.bloom_invalid)
        self.assertIsNone(invalid.bloom)
        self.assertEqual(normalize(base()).bloom, None)


class ImageTests(unittest.TestCase):
    def test_markdown_and_html_images(self):
        question = normalize(
            base(
                stem=(
                    'See ![alt text](a.png) and ![](b.png) and '
                    '<img src="c.png" alt="C alt"> and <img src="d.png">.'
                )
            )
        )
        self.assertEqual(len(question.images), 4)
        alts = [(image.src, image.alt) for image in question.images]
        self.assertIn(("a.png", "alt text"), alts)
        self.assertIn(("b.png", ""), alts)
        self.assertIn(("c.png", "C alt"), alts)
        self.assertIn(("d.png", None), alts)

    def test_image_field_and_dedupe(self):
        question = normalize(
            base(
                stem="Look: ![Map of Mars](map.png)",
                image={"src": "map.png", "alt": "Map of Mars"},
            )
        )
        self.assertEqual(len(question.images), 1)
        self.assertEqual(question.images[0].alt, "Map of Mars")

    def test_option_image(self):
        question = normalize(
            base(
                options=[
                    {"text": "Mars", "image": {"src": "mars.png", "alt": "Mars"}},
                    "Venus",
                    "Earth",
                ]
            )
        )
        self.assertEqual(len(question.images), 1)
        self.assertEqual(question.images[0].where, "option A")


class StructureTests(unittest.TestCase):
    def test_generated_id(self):
        question = normalize({"stem": "Q?", "type": "true_false", "answer": True})
        self.assertEqual(question.id, "Q1")
        self.assertTrue(question.missing_id)

    def test_malformed_entries_and_missing_stem(self):
        question = normalize("not an object")
        self.assertIn("not an object", question.malformed)
        missing = normalize({"id": "Q9", "options": ["A", "B"]})
        self.assertIn("stem", missing.malformed)

    def test_bank_level_errors(self):
        with self.assertRaises(BankFormatError):
            normalize_bank([], "x", "json")
        with self.assertRaises(BankFormatError):
            normalize_bank({"questions": []}, "x", "json")


if __name__ == "__main__":
    unittest.main()
