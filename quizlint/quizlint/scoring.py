"""Quality scoring for lint results."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable

__all__ = ["Score", "compute_score", "grade_for"]

_GRADE_BANDS = ((90.0, "A"), (80.0, "B"), (70.0, "C"), (60.0, "D"))


def grade_for(value: float) -> str:
    for threshold, grade in _GRADE_BANDS:
        if value >= threshold:
            return grade
    return "F"


@dataclass(frozen=True)
class Score:
    value: float
    grade: str
    penalty: float
    budget: float
    formula: str


def compute_score(
    findings: Iterable, question_count: int, weights: Dict[str, float], budget_per_question: float
) -> Score:
    penalty = sum(float(weights[finding.severity]) for finding in findings)
    budget = max(0.0, float(question_count) * float(budget_per_question))
    if budget <= 0:
        value = 0.0
    else:
        value = 100.0 * max(0.0, 1.0 - penalty / budget)
    value = round(value, 1)
    formula = (
        "100 x max(0, 1 - penalty / (questions x budget_per_question)); "
        "penalty weights error=%g, warning=%g, info=%g; budget=%g per question"
        % (
            weights.get("error", 0),
            weights.get("warning", 0),
            weights.get("info", 0),
            budget_per_question,
        )
    )
    return Score(value=value, grade=grade_for(value), penalty=penalty, budget=budget, formula=formula)
