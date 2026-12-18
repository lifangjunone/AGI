"""Question-level structural checks."""

from __future__ import annotations

from typing import Iterator

from ..registry import Issue, rule
from ._helpers import clip


@rule(
    rule_id="QL001",
    name="Malformed question object",
    category="structure",
    severity="error",
    summary="The question entry is not an object, or its stem/options are unusable.",
    rationale=(
        "Every downstream check needs a stem and a well-formed option list. Catching "
        "structural damage first prevents misleading secondary findings."
    ),
)
def malformed_question(context, question, settings) -> Iterator[Issue]:
    if not question.malformed:
        return
    raw = question.source.get("raw") if isinstance(question.source, dict) else None
    evidence = [
        ("question_index", str(question.index)),
        ("question_id", question.id),
        ("problem", question.malformed),
    ]
    if raw is not None:
        evidence.append(("entry", clip(repr(raw))))
    yield Issue(
        message=question.malformed,
        evidence=tuple(evidence),
        suggestion=(
            "Represent every question as an object with a non-empty 'stem' and, for "
            "choice items, a list of 'options'."
        ),
    )
