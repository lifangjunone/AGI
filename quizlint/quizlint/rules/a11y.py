"""Accessibility checks: image alternatives and reading difficulty."""

from __future__ import annotations

from typing import Iterator

from ..registry import Issue, rule
from ..textutil import normalize_text, readability
from ._helpers import clip, param


@rule(
    rule_id="QL501",
    name="Image without alternative text",
    category="accessibility",
    severity="error",
    summary="A referenced image has no alt text.",
    rationale=(
        "Screen-reader users cannot answer image-dependent items without a text "
        "alternative. This is a hard WCAG failure, not a style preference."
    ),
)
def missing_alt_text(context, question, settings) -> Iterator[Issue]:
    for image in question.images:
        if image.alt is not None and image.alt.strip():
            continue
        yield Issue(
            message="Image %r in the %s has no alternative text." % (clip(image.src, 90), image.where),
            evidence=(
                ("image_src", image.src),
                ("location", image.where),
                ("alt_text", "(missing or empty)"),
                ("question_type", question.type),
            ),
            suggestion=(
                "Add concise alt text that conveys the information needed to answer. "
                'Use alt="" only when the image is purely decorative.'
            ),
        )


@rule(
    rule_id="QL502",
    name="Reading level too high",
    category="accessibility",
    severity="warning",
    summary="The item's reading grade or ease score exceeds the configured limit.",
    rationale=(
        "Readability above the target audience creates construct-irrelevant difficulty: "
        "the item measures reading, not the subject being taught."
    ),
    params={"max_grade_level": 12.0, "min_reading_ease": 30.0, "min_words": 20},
)
def readability_too_hard(context, question, settings) -> Iterator[Issue]:
    language = (context.bank.language or "en").casefold()
    if not language.startswith("en"):
        return
    text = question.stem
    stats = readability(text)
    if stats.words < int(param(settings, "min_words")):
        return
    max_grade = float(param(settings, "max_grade_level"))
    min_ease = float(param(settings, "min_reading_ease"))
    too_hard = stats.grade_level > max_grade
    too_dense = stats.reading_ease < min_ease
    if not (too_hard or too_dense):
        return
    reasons = []
    if too_hard:
        reasons.append("grade %.1f > %.1f" % (stats.grade_level, max_grade))
    if too_dense:
        reasons.append("reading ease %.1f < %.1f" % (stats.reading_ease, min_ease))
    yield Issue(
        message="Reading difficulty is above the configured limit (%s)." % "; ".join(reasons),
        evidence=(
            ("grade_level", "%.1f" % stats.grade_level),
            ("reading_ease", "%.1f" % stats.reading_ease),
            ("words", str(stats.words)),
            ("sentences", str(stats.sentences)),
            ("thresholds", "grade <= %.1f, ease >= %.1f" % (max_grade, min_ease)),
        ),
        suggestion=(
            "Split long sentences, replace rare technical vocabulary with a glossary "
            "link, or move unnecessary context into a separate stimulus."
        ),
    )


@rule(
    rule_id="QL503",
    name="Reading level above target grade",
    category="accessibility",
    severity="warning",
    summary="The item reads several grade levels above its declared target grade.",
    rationale=(
        "Target-grade metadata is used to assemble differentiated papers. A large gap "
        "means the item will land in the wrong tier."
    ),
    params={"max_gap": 3.0, "min_words": 15},
)
def grade_level_mismatch(context, question, settings) -> Iterator[Issue]:
    language = (context.bank.language or "en").casefold()
    if not language.startswith("en"):
        return
    target = question.grade if question.grade is not None else context.bank.grade
    if target is None:
        return
    text = question.stem
    stats = readability(text)
    if stats.words < int(param(settings, "min_words")):
        return
    gap = stats.grade_level - float(target)
    if gap <= float(param(settings, "max_gap")):
        return
    yield Issue(
        message="Item reads at grade %.1f but is tagged for grade %g (gap %.1f)."
        % (stats.grade_level, target, gap),
        evidence=(
            ("target_grade", "%g" % target),
            ("observed_grade", "%.1f" % stats.grade_level),
            ("gap", "%.1f" % gap),
            ("words", str(stats.words)),
        ),
        suggestion=(
            "Simplify vocabulary and sentence length, or retag the item for the grade "
            "level it actually requires."
        ),
    )


@rule(
    rule_id="QL504",
    name="Uninformative alt text",
    category="accessibility",
    severity="info",
    summary="Alt text is generic or too short to convey the image's content.",
    rationale=(
        'Alt text such as "image" or "diagram" satisfies syntax checks but gives a '
        "screen-reader user no usable information."
    ),
    params={"min_alt_chars": 4, "generic_alts": ["image", "picture", "photo", "figure", "diagram", "chart", "graph", "illustration", "img"]},
)
def uninformative_alt(context, question, settings) -> Iterator[Issue]:
    generic = {normalize_text(str(item)) for item in param(settings, "generic_alts")}
    minimum = int(param(settings, "min_alt_chars"))
    for image in question.images:
        if image.alt is None or not image.alt.strip():
            continue
        normalised = normalize_text(image.alt)
        if normalised in generic:
            reason = "generic"
        elif len(normalised) < minimum:
            reason = "too short"
        else:
            continue
        yield Issue(
            message='Alt text "%s" is %s.' % (clip(image.alt, 60), reason),
            evidence=(
                ("image_src", image.src),
                ("location", image.where),
                ("alt_text", image.alt),
                ("reason", reason),
            ),
            suggestion=(
                "Describe the information the image conveys, not the fact that it is an "
                'image (e.g. "Map highlighting France in western Europe").'
            ),
        )
