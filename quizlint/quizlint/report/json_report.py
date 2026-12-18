"""Machine-readable JSON report."""

from __future__ import annotations

import json
from typing import Any, Dict

from .. import __version__
from ..engine import LintResult

__all__ = ["build_report", "render_json"]


def build_report(result: LintResult) -> Dict[str, Any]:
    bank = result.bank
    return {
        "schema_version": "1.0",
        "tool": {"name": "quizlint", "version": __version__},
        "generated_at": result.generated_at,
        "elapsed_ms": result.elapsed_ms,
        "bank": {
            "path": bank.path,
            "format": bank.format,
            "title": bank.title,
            "language": bank.language,
            "grade": bank.grade,
            "question_count": len(bank.questions),
            "metadata": bank.metadata,
        },
        "score": {
            "value": result.score.value,
            "grade": result.score.grade,
            "penalty": result.score.penalty,
            "budget": result.score.budget,
            "formula": result.score.formula,
        },
        "summary": result.summary,
        "findings": [finding.to_dict() for finding in result.findings],
        "by_question": [summary.to_dict() for summary in result.by_question],
        "by_rule": [summary.to_dict() for summary in result.by_rule],
        "config": result.config.to_dict(),
    }


def render_json(result: LintResult, indent: int = 2) -> str:
    return json.dumps(build_report(result), indent=indent, ensure_ascii=False) + "\n"
