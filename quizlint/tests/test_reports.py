"""Report renderer tests."""

from __future__ import annotations

import json
import unittest
from html.parser import HTMLParser

from quizlint.report.html import render_html
from quizlint.report.json_report import build_report, render_json
from quizlint.report.terminal import TerminalOptions, render_terminal
from tests.support import clean_question, lint_fixture, lint_questions


class JsonReportTests(unittest.TestCase):
    def setUp(self):
        self.result = lint_fixture("defective_bank.json")

    def test_schema_and_counts(self):
        payload = build_report(self.result)
        self.assertEqual(payload["schema_version"], "1.0")
        self.assertEqual(payload["tool"]["name"], "quizlint")
        self.assertEqual(payload["bank"]["question_count"], 13)
        self.assertEqual(payload["summary"]["findings"], len(self.result.findings))
        self.assertEqual(payload["summary"]["by_severity"]["error"], 11)
        self.assertEqual(len(payload["by_question"]), 13)
        self.assertEqual(len(payload["by_rule"]), 30)
        self.assertIn("formula", payload["score"])
        self.assertIn("rules", payload["config"])

    def test_finding_evidence_shape(self):
        payload = build_report(self.result)
        finding = next(item for item in payload["findings"] if item["rule_id"] == "QL102")
        self.assertEqual(finding["severity"], "error")
        self.assertEqual(finding["question"]["id"], "DEF-002")
        self.assertTrue(finding["evidence"])
        self.assertTrue(all("label" in row and "value" in row for row in finding["evidence"]))

    def test_render_is_valid_json_and_keeps_unicode(self):
        result = lint_questions([clean_question()], title="题库 · 测试")
        text = render_json(result)
        payload = json.loads(text)
        self.assertEqual(payload["bank"]["title"], "题库 · 测试")
        self.assertIn("题库", text)
        self.assertNotIn("\\u", text)


class TerminalReportTests(unittest.TestCase):
    def setUp(self):
        self.result = lint_fixture("defective_bank.json")

    def test_plain_output(self):
        text = render_terminal(self.result, TerminalOptions(color=False))
        self.assertNotIn("\x1b[", text)
        self.assertIn("QuizLint", text)
        self.assertIn("QL102", text)
        self.assertIn("Quality gate: FAIL", text)
        self.assertIn("ERRORS (11)", text)

    def test_colour_output(self):
        text = render_terminal(self.result, TerminalOptions(color=True))
        self.assertIn("\x1b[", text)
        self.assertIn("\x1b[31m", text)

    def test_group_by_question(self):
        text = render_terminal(
            self.result, TerminalOptions(color=False, group_by="question")
        )
        self.assertIn("QUESTION #2", text)
        self.assertIn("QUALITY", text.upper())

    def test_quiet(self):
        text = render_terminal(self.result, TerminalOptions(color=False, quiet=True))
        self.assertEqual(text.count("\n"), 1)
        self.assertIn("32 findings", text)

    def test_no_evidence(self):
        text = render_terminal(
            self.result, TerminalOptions(color=False, show_evidence=False)
        )
        self.assertNotIn("available_keys", text)

    def test_clean_output(self):
        result = lint_questions([clean_question()])
        text = render_terminal(result, TerminalOptions(color=False))
        self.assertIn("No findings", text)
        self.assertIn("100.0/100", text)


class _Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = 0

    def handle_starttag(self, tag, attrs):
        self.tags += 1


class HtmlReportTests(unittest.TestCase):
    def setUp(self):
        self.result = lint_fixture("defective_bank.json")
        self.html = render_html(self.result)

    def test_self_contained_document(self):
        self.assertTrue(self.html.startswith("<!doctype html>"))
        self.assertIn('id="finding-search"', self.html)
        self.assertIn('data-severity="error"', self.html)
        self.assertIn("QL102", self.html)
        self.assertIn("Quality score", self.html)
        self.assertNotIn("<link", self.html)
        self.assertNotIn("http://", self.html)
        self.assertNotIn("https://", self.html)
        self.assertIn("<style>", self.html)
        self.assertIn("<script>", self.html)

    def test_parses_as_html(self):
        parser = _Parser()
        parser.feed(self.html)
        parser.close()
        self.assertGreater(parser.tags, 50)

    def test_escapes_content(self):
        question = clean_question(
            explanation="Option C is correct. <img src=x onerror=alert(1)>"
        )
        result = lint_questions([question], title="<script>alert('x')</script>")
        html = render_html(result)
        self.assertNotIn("<script>alert('x')</script>", html)
        self.assertIn("&lt;script&gt;alert", html)
        self.assertNotIn("<img src=x onerror=alert(1)>", html)
        self.assertIn("&lt;img src=x onerror=alert(1)&gt;", html)

    def test_clean_state(self):
        result = lint_questions([clean_question()])
        html = render_html(result)
        self.assertIn("Ship-ready", html)
        self.assertIn("No findings", html)
        self.assertIn("100.0", html)

    def test_unicode_title(self):
        result = lint_questions([clean_question()], title="题库 · 测试")
        html = render_html(result)
        self.assertIn("题库 · 测试", html)


if __name__ == "__main__":
    unittest.main()
