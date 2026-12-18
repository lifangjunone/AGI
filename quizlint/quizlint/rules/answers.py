"""Answer-key checks."""

from __future__ import annotations

import re
from typing import Iterator, List, Tuple

from ..registry import Issue, rule
from ..textutil import normalize_text
from ._helpers import answer_keys_text, clip, join_options, raw_answer_text


@rule(
    rule_id="QL101",
    name="Missing answer key",
    category="answer",
    severity="error",
    summary="No answer is supplied, or the supplied value is empty.",
    rationale=(
        "An item without a key cannot be scored or moderated. It is the most "
        "fundamental defect a quiz bank can contain."
    ),
)
def missing_answer(context, question, settings) -> Iterator[Issue]:
    if question.answer_unresolved != "missing":
        return
    yield Issue(
        message="The question has no answer key.",
        evidence=(
            ("answer", raw_answer_text(question)),
            ("question_type", question.type),
            ("option_count", str(len(question.options))),
        ),
        suggestion=(
            "Add an 'answer' field using an option letter (e.g. \"B\"), a 1-based "
            "index, an exact option text, or a list for multi-select items."
        ),
    )


@rule(
    rule_id="QL102",
    name="Answer key does not resolve",
    category="answer",
    severity="error",
    summary="The key points to an option letter or index that does not exist.",
    rationale=(
        "Dangling keys usually survive a round of option editing. Students then "
        "cannot be marked, and autograders silently mis-score the item."
    ),
)
def invalid_answer(context, question, settings) -> Iterator[Issue]:
    if question.answer_unresolved not in ("invalid_key", "unsupported"):
        return
    keys = ", ".join(option.key for option in question.options) or "(none)"
    yield Issue(
        message="The answer key does not match any available option: %s" % question.answer_detail,
        evidence=(
            ("answer", raw_answer_text(question)),
            ("available_keys", keys),
            ("option_count", str(len(question.options))),
            ("resolution_error", question.answer_detail),
        ),
        suggestion=(
            "Use one of the listed option keys or 1-based indexes, or add the option "
            "that the key refers to."
        ),
    )


@rule(
    rule_id="QL103",
    name="Answer text does not match options",
    category="answer",
    severity="error",
    summary="A free-text key matches none of the option texts for a choice item.",
    rationale=(
        "Text keys drift when options are reworded. Comparing normalised option text "
        "catches stale keys that a letter-only check would miss."
    ),
)
def text_answer_mismatch(context, question, settings) -> Iterator[Issue]:
    if question.answer_unresolved != "text_mismatch":
        return
    yield Issue(
        message="The answer text does not match any option: %s" % question.answer_detail,
        evidence=(
            ("answer", raw_answer_text(question)),
            ("options", join_options(question.options)),
            ("resolution_error", question.answer_detail),
        ),
        suggestion=(
            "Use the option letter, or copy the option text exactly. Matching ignores "
            "case, surrounding punctuation and extra whitespace."
        ),
    )


@rule(
    rule_id="QL104",
    name="Several keys in a single-choice item",
    category="answer",
    severity="error",
    summary="A single-choice question resolves to more than one correct option.",
    rationale=(
        "Single-choice items are scored with exactly one correct answer. Multiple "
        "keys make the scoring rule ambiguous and often signal a copied multi-select item."
    ),
)
def multiple_keys_single_choice(context, question, settings) -> Iterator[Issue]:
    if question.type != "single_choice" or len(question.answer_keys) <= 1:
        return
    yield Issue(
        message="Single-choice question resolves to %d correct options (%s)."
        % (len(question.answer_keys), ", ".join(question.answer_keys)),
        evidence=(
            ("question_type", question.type),
            ("resolved_keys", answer_keys_text(question)),
            ("answer_texts", clip(" | ".join(question.answer_texts))),
        ),
        suggestion=(
            "Keep exactly one key, or change the type to 'multiple_choice' if several "
            "options really are correct."
        ),
    )


def _canonical_answer(value) -> str:
    if isinstance(value, bool):
        return "bool:%s" % value
    if isinstance(value, int):
        return "index:%d" % value
    text = normalize_text(str(value))
    if re.fullmatch(r"[a-z]", text):
        return "letter:%s" % text.upper()
    return "text:%s" % text


@rule(
    rule_id="QL105",
    name="Repeated answer key",
    category="answer",
    severity="warning",
    summary="The answer list contains the same key more than once.",
    rationale=(
        "Repeated keys inflate multi-select scoring, confuse reviewers and often "
        "indicate a copy/paste error."
    ),
)
def duplicate_answer_key(context, question, settings) -> Iterator[Issue]:
    raw = question.answer_raw
    if not isinstance(raw, (list, tuple)) or len(raw) < 2:
        return
    seen = {}
    duplicates: List[Tuple[str, int, int]] = []
    for position, value in enumerate(raw):
        canonical = _canonical_answer(value)
        if canonical in seen:
            duplicates.append((str(value), seen[canonical] + 1, position + 1))
        else:
            seen[canonical] = position
    if not duplicates:
        return
    labels = ", ".join(
        "%s (positions %d and %d)" % (value, first, second)
        for value, first, second in duplicates
    )
    yield Issue(
        message="The answer list repeats a key: %s." % labels,
        evidence=(
            ("raw_answer", raw_answer_text(question)),
            ("resolved_keys", answer_keys_text(question)),
            ("duplicates", labels),
        ),
        suggestion="Remove the repeated entry so each correct option appears once.",
    )
