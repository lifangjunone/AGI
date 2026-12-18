"""Stem clarity checks: negation, vagueness and missing context."""

from __future__ import annotations

import re
from typing import Iterator

from ..registry import Issue, rule
from ..textutil import infer_bloom, negation_cues, tokens, vague_quantifiers
from ._helpers import clip, param

_DANGLING_RE = re.compile(
    r"\b(?:"
    r"the above(?!\s+(?:options?|statements?|choices?))"
    r"|as shown above"
    r"|as mentioned (?:above|earlier)"
    r"|according to the above"
    r"|the previous (?:question|passage|text|figure)"
    r"|the preceding (?:question|passage|text|figure)"
    r"|refer to the (?:passage|figure|diagram) (?:above|below)"
    r")\b",
    re.IGNORECASE,
)

_INSTRUCTION_RE = re.compile(
    r"^(?:choose|select|pick|read|look at|complete|fill in|answer|write|find|show|use|draw|label|match)\b",
    re.IGNORECASE,
)


@rule(
    rule_id="QL301",
    name="Multiple negations in stem",
    category="stem",
    severity="warning",
    summary="The stem contains two or more negation cues.",
    rationale=(
        "Double negatives make the task ambiguous even for strong readers, and they "
        "frequently produce answer keys that contradict the intended question."
    ),
    params={"min_cues": 2},
)
def multiple_negation(context, question, settings) -> Iterator[Issue]:
    cues = negation_cues(question.stem)
    minimum = int(param(settings, "min_cues"))
    if len(cues) < minimum:
        return
    yield Issue(
        message="The stem contains %d negation cues (%s)." % (len(cues), ", ".join(cues)),
        evidence=(
            ("negation_cues", ", ".join(cues)),
            ("stem", clip(question.stem, 220)),
        ),
        suggestion=(
            "Rewrite the stem in positive form, or split it into two questions. If a "
            "negative stem is essential, highlight the negative word (e.g. NOT)."
        ),
    )


@rule(
    rule_id="QL302",
    name="Vague quantifier",
    category="stem",
    severity="info",
    summary="The stem relies on an unspecified amount or frequency.",
    rationale=(
        "Words such as 'many' or 'often' are not measurable, so learners cannot tell "
        "which answer the author intended. Numeric anchors make items defensible."
    ),
)
def vague_quantifier(context, question, settings) -> Iterator[Issue]:
    cues = vague_quantifiers(question.stem)
    if not cues:
        return
    yield Issue(
        message="The stem uses vague quantification: %s." % ", ".join(cues),
        evidence=(
            ("quantifiers", ", ".join(cues)),
            ("stem", clip(question.stem, 220)),
        ),
        suggestion=(
            "Replace vague quantifiers with a measurable range, count or explicit "
            "condition (e.g. 'more than half of the students')."
        ),
    )


@rule(
    rule_id="QL303",
    name="Underspecified stem",
    category="stem",
    severity="warning",
    summary="The stem is very short and has no question mark, blank or task verb.",
    rationale=(
        "A fragment such as 'Temperature units' does not tell the learner what to do. "
        "The item may be missing instructions that were lost during import."
    ),
    params={"max_words": 11},
)
def underspecified_stem(context, question, settings) -> Iterator[Issue]:
    if not question.is_choice or question.type == "true_false":
        return
    stem = question.stem
    if "?" in stem or re.search(r"_{2,}|\.{3,}|\u2026", stem):
        return
    words = tokens(stem)
    if len(words) >= int(param(settings, "max_words")):
        return
    if infer_bloom(stem)[2] == "high":
        return
    if _INSTRUCTION_RE.match(stem.lstrip()):
        return
    yield Issue(
        message="The stem is only %d words long and contains no question mark, blank or task verb."
        % len(words),
        evidence=(
            ("stem", clip(stem, 160)),
            ("word_count", str(len(words))),
            ("max_words", str(param(settings, "max_words"))),
        ),
        suggestion=(
            "Write a complete question, for example 'Which unit is used to measure "
            "temperature?' or add a completion blank."
        ),
    )


@rule(
    rule_id="QL304",
    name="Dangling external reference",
    category="stem",
    severity="warning",
    summary="The stem refers to material that is not included in the item.",
    rationale=(
        "References such as 'according to the above' only work inside a shared "
        "stimulus. When items are shuffled or exported alone, the reference dangles."
    ),
)
def dangling_reference(context, question, settings) -> Iterator[Issue]:
    match = _DANGLING_RE.search(question.stem)
    if match is None:
        return
    yield Issue(
        message='The stem refers to external context ("%s") without including it.' % match.group(0),
        evidence=(
            ("reference", match.group(0)),
            ("stem", clip(question.stem, 220)),
        ),
        suggestion=(
            "Inline the passage, figure or previous result inside the stem, or use a "
            "shared stimulus block that is always displayed with the question."
        ),
    )
