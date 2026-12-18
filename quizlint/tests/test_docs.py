"""Documentation and packaging consistency checks."""

from __future__ import annotations

import re
import unittest

from quizlint import __version__
from quizlint.registry import list_rules
from tests.support import ROOT


class DocumentationTests(unittest.TestCase):
    def test_every_rule_is_documented(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for spec in list_rules():
            self.assertIn(spec.id, readme, "%s is missing from README.md" % spec.id)

    def test_versions_agree(self):
        pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        match = re.search(r'^version\s*=\s*"([^"]+)"', pyproject, re.MULTILINE)
        self.assertIsNotNone(match)
        self.assertEqual(match.group(1), __version__)

    def test_readme_contains_core_commands(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for command in (
            "python3 -m quizlint lint",
            "python3 -m unittest discover -s tests",
            "bash scripts/demo.sh",
            "pip install -e .",
        ):
            self.assertIn(command, readme)


if __name__ == "__main__":
    unittest.main()
