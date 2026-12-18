"""Tests for the dependency-free YAML subset parser."""

from __future__ import annotations

import io
import unittest

from quizlint.yamlish import YamlError, load_yaml, parse_yaml


class YamlScalarTests(unittest.TestCase):
    def test_scalar_types_and_comments(self):
        data = parse_yaml(
            """
# leading comment
title: Test bank
count: 3
ratio: 1.5
enabled: true
disabled: no
nothing: null
quoted: "a: b # not a comment"
single: 'it''s fine'
version: 08
"""
        )
        self.assertEqual(data["title"], "Test bank")
        self.assertEqual(data["count"], 3)
        self.assertEqual(data["ratio"], 1.5)
        self.assertIs(data["enabled"], True)
        self.assertIs(data["disabled"], False)
        self.assertIsNone(data["nothing"])
        self.assertEqual(data["quoted"], "a: b # not a comment")
        self.assertEqual(data["single"], "it's fine")
        self.assertEqual(data["version"], "08")

    def test_nested_mappings_sequences_and_flow_values(self):
        data = parse_yaml(
            """
list:
  - one
  - two
nested:
  a: 1
  b:
    - x
    - y
flow: [1, "two", {k: v, n: [3, 4]}]
objects:
  - id: Q1
    options:
      - Mars
      - Venus
  - {id: Q2, answer: A}
"""
        )
        self.assertEqual(data["list"], ["one", "two"])
        self.assertEqual(data["nested"], {"a": 1, "b": ["x", "y"]})
        self.assertEqual(data["flow"], [1, "two", {"k": "v", "n": [3, 4]}])
        self.assertEqual(data["objects"][0]["options"], ["Mars", "Venus"])
        self.assertEqual(data["objects"][1], {"id": "Q2", "answer": "A"})

    def test_block_scalars(self):
        data = parse_yaml(
            """
literal: |
  line one
  line two
folded: >-
  line one
  line two
keep: |+
  one

clip: |
  one
"""
        )
        self.assertEqual(data["literal"], "line one\nline two\n")
        self.assertEqual(data["folded"], "line one line two")
        self.assertTrue(data["keep"].startswith("one"))
        self.assertEqual(data["clip"], "one\n")

    def test_document_markers_and_quoted_keys(self):
        data = parse_yaml(
            """---
"title": value
...
"""
        )
        self.assertEqual(data["title"], "value")

    def test_sequence_of_mappings_with_nested_block(self):
        data = parse_yaml(
            """
questions:
  - id: Q1
    stem: >
      A folded stem
      over two lines
    options: [A, B]
    meta:
      source: unit
  - id: Q2
    stem: Plain
"""
        )
        self.assertEqual(data["questions"][0]["stem"], "A folded stem over two lines\n")
        self.assertEqual(data["questions"][0]["meta"], {"source": "unit"})
        self.assertEqual(data["questions"][1]["stem"], "Plain")

    def test_load_yaml_stream(self):
        self.assertEqual(load_yaml(io.StringIO("a: 1\n")), {"a": 1})


class YamlErrorTests(unittest.TestCase):
    def assert_error(self, text, fragment):
        with self.assertRaises(YamlError) as caught:
            parse_yaml(text)
        self.assertIn(fragment, str(caught.exception).lower())

    def test_empty_document(self):
        self.assert_error("", "empty")

    def test_duplicate_key(self):
        self.assert_error("a: 1\na: 2\n", "duplicate key")

    def test_tab_indentation(self):
        self.assert_error("\ta: 1\n", "tab")

    def test_anchor_rejected(self):
        self.assert_error("a: &anchor 1\n", "anchors")

    def test_unterminated_quote(self):
        self.assert_error("a: 'oops\n", "unterminated")

    def test_unterminated_flow(self):
        self.assert_error("a: [1, 2\n", "unterminated flow")

    def test_unexpected_indent(self):
        self.assert_error("a: 1\n  b: 2\n", "unexpected indentation")

    def test_block_scalar_header_indicator_rejected(self):
        self.assert_error("a: |2\n  text\n", "unsupported block scalar")


if __name__ == "__main__":
    unittest.main()
