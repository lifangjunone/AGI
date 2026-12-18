"""Shared helpers for the QuizLint test suite."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any, Dict, List, Optional

from quizlint.config import Config, default_config
from quizlint.engine import LintResult, lint_bank
from quizlint.loader import load_bank
from quizlint.model import Bank, normalize_bank

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
GENERATED_AT = "2026-01-01T00:00:00+00:00"


def clean_question(**overrides: Any) -> Dict[str, Any]:
    question: Dict[str, Any] = {
        "id": "Q1",
        "type": "single_choice",
        "stem": "Which planet is known as the Red Planet?",
        "options": ["Mars", "Venus", "Jupiter", "Mercury"],
        "answer": "A",
        "explanation": "A is correct because iron oxide dust gives Mars its red colour.",
        "bloom": "remember",
        "difficulty": "easy",
        "grade": 6,
    }
    question.update(overrides)
    return question


def bank_of(questions: List[Any], **metadata: Any) -> Bank:
    data: Dict[str, Any] = {"title": "Test bank", "language": "en", "grade": 6, "questions": questions}
    data.update(metadata)
    return normalize_bank(copy.deepcopy(data), "test-bank.json", "json")


def lint_questions(
    questions: List[Any], config: Optional[Config] = None, **metadata: Any
) -> LintResult:
    return lint_bank(bank_of(questions, **metadata), config or default_config(), generated_at=GENERATED_AT)


def lint_fixture(name: str, config: Optional[Config] = None) -> LintResult:
    bank = load_bank(str(EXAMPLES / name))
    return lint_bank(bank, config or default_config(), generated_at=GENERATED_AT)


def rule_ids(result: LintResult) -> List[str]:
    return [finding.rule_id for finding in result.findings]


def findings_for(result: LintResult, rule_id: str) -> List[Any]:
    return [finding for finding in result.findings if finding.rule_id == rule_id]


def has_rule(result: LintResult, rule_id: str) -> bool:
    return any(finding.rule_id == rule_id for finding in result.findings)
