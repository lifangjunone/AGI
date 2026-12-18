"""Metadata, explanations and duplicate-content checks."""

from __future__ import annotations

import re
from typing import Iterator, List

from ..registry import Issue, rule
from ..textutil import jaccard, normalize_stem, tokens, visible_text
from ._helpers import clip, param

_ANSWER_PATTERNS = (
    re.compile(
        r"(?i:\b(?:correct\s+)?(?:answer|option|choice)\s*(?:is|:|-)?\s*)\(?([A-Z])"
        r"(?![A-Za-z])(?=\s*(?:[.,;:)]|$|\bis\s+(?:the\s+)?(?:correct|right)\b|\bbecause\b))"
    ),
    re.compile(r"\b([A-Z])\s+is\s+(?:the\s+)?correct\b"),
)


@rule(
    rule_id="QL601",
    name="Missing explanation",
    category="metadata",
    severity="warning",
    summary="The question has no explanation or rationale.",
    rationale=(
        "Explanations turn a test into a learning event and give reviewers the "
        "author's intended reasoning, which makes moderation much faster."
    ),
)
def missing_explanation(context, question, settings) -> Iterator[Issue]:
    if question.explanation.strip():
        return
    yield Issue(
        message="The question has no explanation.",
        evidence=(
            ("question_type", question.type),
            ("answer_keys", ", ".join(question.answer_keys) or "(unresolved)"),
        ),
        suggestion=(
            "Add a rationale that explains why the key is correct and, ideally, why "
            "the strongest distractor is wrong."
        ),
    )


@rule(
    rule_id="QL602",
    name="Explanation cites a different option",
    category="metadata",
    severity="error",
    summary="The rationale names an option letter that is not the key.",
    rationale=(
        "A rationale that points at option C while the key says A is a direct "
        "contradiction. Learners who read the explanation learn the wrong answer."
    ),
)
def explanation_mismatch(context, question, settings) -> Iterator[Issue]:
    if not question.answer_keys or not question.explanation.strip():
        return
    referenced: List[str] = []
    for pattern in _ANSWER_PATTERNS:
        for match in pattern.finditer(question.explanation):
            letter = match.group(1)
            if letter not in referenced:
                referenced.append(letter)
    if not referenced:
        return
    if set(referenced) & set(question.answer_keys):
        return
    yield Issue(
        message="The explanation cites option(s) %s but the key is %s."
        % (", ".join(referenced), ", ".join(question.answer_keys)),
        evidence=(
            ("answer_key", ", ".join(question.answer_keys)),
            ("referenced_in_explanation", ", ".join(referenced)),
            ("explanation", clip(question.explanation, 240)),
            ("options", " | ".join("%s. %s" % (o.key, clip(o.text, 40)) for o in question.options)),
        ),
        suggestion="Update the explanation to match the key, or correct the key if the explanation is right.",
    )


@rule(
    rule_id="QL603",
    name="Explanation too brief",
    category="metadata",
    severity="info",
    summary="The explanation is shorter than the configured minimum.",
    rationale=(
        "Very short rationales tend to restate the answer instead of teaching the "
        "reasoning, which limits their formative value."
    ),
    params={"min_chars": 20},
)
def explanation_too_brief(context, question, settings) -> Iterator[Issue]:
    text = visible_text(question.explanation)
    if not text:
        return
    minimum = int(param(settings, "min_chars"))
    if len(text) >= minimum:
        return
    yield Issue(
        message="Explanation is only %d characters long (minimum %d)." % (len(text), minimum),
        evidence=(
            ("explanation", clip(question.explanation, 120)),
            ("length", str(len(text))),
            ("minimum", str(minimum)),
        ),
        suggestion="Explain the reasoning in a full sentence, not just 'Because' or the answer letter.",
    )


@rule(
    rule_id="QL604",
    name="Missing question id",
    category="metadata",
    severity="warning",
    summary="The question has no stable identifier.",
    rationale=(
        "Stable ids are required for moderation comments, item banking, analytics and "
        "repeatable ignore rules. Falling back to positional ids breaks on reordering."
    ),
)
def missing_id(context, question, settings) -> Iterator[Issue]:
    if not question.missing_id:
        return
    yield Issue(
        message="The question has no id; the positional id %r was generated." % question.id,
        evidence=(("question_index", str(question.index)), ("generated_id", question.id)),
        suggestion='Add a stable, unique "id" such as "SCI-042".',
    )


@rule(
    rule_id="QL605",
    name="Duplicate question id",
    category="metadata",
    severity="error",
    summary="The same id is used by more than one question.",
    rationale=(
        "Duplicate ids make analytics, ignore rules and moderation threads ambiguous. "
        "One of the items will overwrite the other in most item banks."
    ),
)
def duplicate_id(context, question, settings) -> Iterator[Issue]:
    group = context.id_groups.get(question.id.casefold(), [])
    if len(group) < 2 or group[0].index == question.index:
        return
    first = group[0]
    yield Issue(
        message='Question id "%s" is also used by question #%d.' % (question.id, first.index),
        evidence=(
            ("question_id", question.id),
            ("first_occurrence", "#%d" % first.index),
            ("duplicate_occurrence", "#%d" % question.index),
            ("occurrences", str(len(group))),
        ),
        suggestion="Give every question a unique id; keep a prefix per bank or unit.",
    )


@rule(
    rule_id="QL606",
    name="Duplicate stem",
    category="metadata",
    severity="error",
    summary="Two questions have the same stem after normalisation.",
    rationale=(
        "Duplicate stems usually indicate accidental copy/paste and inflate the test "
        "blueprint. They also let learners memorise one explanation for two items."
    ),
)
def duplicate_stem(context, question, settings) -> Iterator[Issue]:
    if not question.stem or question.malformed:
        return
    group = context.stem_groups.get(normalize_stem(question.stem), [])
    if len(group) < 2 or group[0].index == question.index:
        return
    first = group[0]
    yield Issue(
        message="The stem duplicates question #%d (%s)." % (first.index, first.id),
        evidence=(
            ("stem", clip(question.stem, 220)),
            ("first_occurrence", "#%d (%s)" % (first.index, first.id)),
            ("occurrences", str(len(group))),
        ),
        suggestion="Remove the duplicate or rewrite the stem to assess a different objective.",
    )


@rule(
    rule_id="QL607",
    name="Near-duplicate stem",
    category="metadata",
    severity="warning",
    summary="Two stems are almost identical but not exactly equal.",
    rationale=(
        "Near-duplicates slip past exact matching and still over-represent one "
        "objective. A token-overlap threshold catches small edits."
    ),
    params={"threshold": 0.85, "min_tokens": 6},
)
def near_duplicate_stem(context, question, settings) -> Iterator[Issue]:
    if not question.stem or question.malformed:
        return
    threshold = float(param(settings, "threshold"))
    minimum = int(param(settings, "min_tokens"))
    current_tokens = tokens(question.stem)
    if len(current_tokens) < minimum:
        return
    best = None
    for other in context.bank.questions:
        if other.index >= question.index or not other.stem or other.malformed:
            continue
        other_tokens = tokens(other.stem)
        if len(other_tokens) < minimum:
            continue
        if normalize_stem(other.stem) == normalize_stem(question.stem):
            continue
        score = jaccard(current_tokens, other_tokens)
        if score >= threshold and (best is None or score > best[1]):
            best = (other, score)
    if best is None:
        return
    other, score = best
    yield Issue(
        message="The stem is %.0f%% identical to question #%d (%s)." % (score * 100, other.index, other.id),
        evidence=(
            ("similarity", "%.2f" % score),
            ("stem", clip(question.stem, 200)),
            ("similar_stem", "#%d: %s" % (other.index, clip(other.stem, 200))),
            ("threshold", "%.2f" % threshold),
        ),
        suggestion="Rewrite one of the stems so each item tests a distinct objective.",
    )
