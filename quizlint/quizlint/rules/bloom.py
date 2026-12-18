"""Bloom / cognitive-level consistency checks."""

from __future__ import annotations

from typing import Iterator

from ..registry import Issue, rule
from ..textutil import BLOOM_LEVELS, BLOOM_RANK, infer_bloom
from ._helpers import clip, param


@rule(
    rule_id="QL401",
    name="Bloom level mismatch",
    category="bloom",
    severity="warning",
    summary="The declared cognitive level is inconsistent with the stem's task verb.",
    rationale=(
        "Bloom tags drive blueprint coverage and adaptive sequencing. A 'remember' tag "
        "on an evaluation task silently distorts the test blueprint."
    ),
    params={"min_gap": 2},
)
def bloom_mismatch(context, question, settings) -> Iterator[Issue]:
    if not question.bloom or question.bloom_invalid:
        return
    observed, verbs, confidence = infer_bloom(question.stem)
    if observed is None:
        return
    declared_rank = BLOOM_RANK[question.bloom]
    observed_rank = BLOOM_RANK[observed]
    gap = abs(declared_rank - observed_rank)
    minimum = int(param(settings, "min_gap"))
    if gap < minimum:
        return
    # Short "Which ...?" questions are only weak evidence of recall. Do not use
    # that weak signal to contradict an apply-level tag, but do use it against
    # higher-order tags.
    if confidence == "low" and declared_rank < BLOOM_RANK["analyze"]:
        return
    signal = (
        "task verb(s): %s" % ", ".join(verbs) if verbs else "short definitional question"
    )
    yield Issue(
        message="Declared Bloom level '%s' conflicts with the stem, which reads as '%s' (gap %d)."
        % (question.bloom, observed, gap),
        evidence=(
            ("declared_level", "%s (rank %d)" % (question.bloom, declared_rank)),
            ("observed_level", "%s (rank %d)" % (observed, observed_rank)),
            ("signal", signal),
            ("confidence", confidence),
            ("stem", clip(question.stem, 220)),
        ),
        suggestion=(
            "Either retag the item as '%s', or rewrite the stem so it demands the "
            "declared '%s' thinking." % (observed, question.bloom)
        ),
    )


@rule(
    rule_id="QL402",
    name="Unknown Bloom level",
    category="bloom",
    severity="warning",
    summary="The cognitive-level tag is not a recognised Bloom value.",
    rationale=(
        "Free-text level labels break analytics. Accepting aliases while rejecting "
        "unknown values keeps report grouping reliable."
    ),
)
def bloom_invalid(context, question, settings) -> Iterator[Issue]:
    if not question.bloom_invalid:
        return
    yield Issue(
        message='Unrecognised Bloom level "%s".' % question.bloom_raw,
        evidence=(
            ("declared_value", question.bloom_raw),
            ("accepted_levels", ", ".join(BLOOM_LEVELS)),
            ("accepted_aliases", "knowledge, comprehension, application, analysis, synthesis, evaluation"),
        ),
        suggestion=(
            "Use one of: %s. Common aliases are accepted automatically."
            % ", ".join(BLOOM_LEVELS)
        ),
    )
