"""Loader and format-detection tests."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from quizlint.loader import LoadError, detect_format, load_bank, load_bank_text


class FormatDetectionTests(unittest.TestCase):
    def test_extensions(self):
        self.assertEqual(detect_format("bank.json", "questions: []"), "json")
        self.assertEqual(detect_format("bank.yaml", '{"questions": []}'), "yaml")
        self.assertEqual(detect_format("bank.yml", "{}"), "yaml")

    def test_sniffing(self):
        self.assertEqual(detect_format("bank.txt", '  {"questions": []}'), "json")
        self.assertEqual(detect_format("bank", "title: bank"), "yaml")


class JsonBankTests(unittest.TestCase):
    def test_load_json(self):
        text = json.dumps(
            {
                "title": "JSON bank",
                "questions": [
                    {
                        "id": "Q1",
                        "stem": "Which planet is red?",
                        "options": ["Mars", "Venus", "Earth"],
                        "answer": "A",
                    }
                ],
            }
        )
        bank = load_bank_text(text, "bank.json")
        self.assertEqual(bank.format, "json")
        self.assertEqual(bank.title, "JSON bank")
        self.assertEqual(len(bank.questions), 1)
        self.assertEqual(bank.questions[0].answer_keys, ["A"])

    def test_invalid_json_has_location(self):
        with self.assertRaises(LoadError) as caught:
            load_bank_text('{"questions": [}', "broken.json")
        self.assertIn("line", str(caught.exception))
        self.assertIn("broken.json", str(caught.exception))

    def test_empty_file(self):
        with self.assertRaises(LoadError):
            load_bank_text("  \n", "empty.json")

    def test_non_object_bank(self):
        with self.assertRaises(LoadError) as caught:
            load_bank_text("[]", "list.json")
        self.assertIn("mapping", str(caught.exception))

    def test_missing_questions(self):
        with self.assertRaises(LoadError):
            load_bank_text('{"title": "x"}', "x.json")

    def test_empty_questions(self):
        with self.assertRaises(LoadError):
            load_bank_text('{"questions": []}', "x.json")


class YamlBankTests(unittest.TestCase):
    def test_load_yaml_bank(self):
        text = """
title: YAML bank
language: en
questions:
  - id: Q1
    type: single_choice
    stem: >
      Which planet is known as
      the Red Planet?
    options: [Mars, Venus, Jupiter]
    answer: A
    explanation: A is correct because Mars is red.
    image:
      src: assets/mars.png
      alt: Mars surface
  - id: Q2
    type: true_false
    stem: The Sun is a star.
    answer: true
    explanation: The Sun is a star.
"""
        bank = load_bank_text(text, "bank.yaml")
        self.assertEqual(bank.format, "yaml")
        self.assertEqual(len(bank.questions), 2)
        self.assertEqual(bank.questions[0].stem, "Which planet is known as the Red Planet?")
        self.assertEqual(bank.questions[0].images[0].alt, "Mars surface")
        self.assertEqual(bank.questions[1].type, "true_false")
        self.assertEqual(bank.questions[1].answer_keys, ["A"])

    def test_yaml_error_reports_line(self):
        with self.assertRaises(LoadError) as caught:
            load_bank_text("questions:\n  - id: Q1\n   bad: indent\n", "bad.yaml")
        self.assertIn("YAML", str(caught.exception))


class FileLoadingTests(unittest.TestCase):
    def test_load_from_file_and_bom(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bank.json"
            path.write_text(
                '\ufeff{"title": "BOM", "questions": [{"id": "Q1", "stem": "Q?", '
                '"options": ["A", "B", "C"], "answer": "A"}]}',
                encoding="utf-8",
            )
            bank = load_bank(str(path))
            self.assertEqual(bank.title, "BOM")
            self.assertEqual(bank.path, str(path))

    def test_missing_file(self):
        with self.assertRaises(LoadError) as caught:
            load_bank("/definitely/not/here.json")
        self.assertIn("not found", str(caught.exception))

    def test_directory_rejected(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(LoadError) as caught:
            load_bank(tmp)
        self.assertIn("directory", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
