"""Option-set checks: duplicates, give-aways and implausible distractors."""

from __future__ import annotations

from itertools import chain
from typing import Iterator, List, Sequence

from ..model import Option
from ..registry import Issue, rule
from ..textutil import contains_token_run, content_tokens, normalize_text, tokens
from ._helpers import clip, join_options, option_lengths, param


@rule(
    rule_id="QL201",
    name="Duplicate options",
    category="options",
    severity="error",
    summary="Two or more options are identical after normalisation.",
    rationale=(
        "Duplicate options make the item unanswerable as written and usually mean an "
        "option was edited without deleting the old copy."
    ),
)
def duplicate_options(context, question, settings) -> Iterator[Issue]:
    seen = {}
    for option in question.options:
        normalised = normalize_text(option.text)
        if not normalised:
            continue
        if normalised in seen:
            first: Option = seen[normalised]
            yield Issue(
                message='Options %s and %s are duplicates ("%s").'
                % (first.key, option.key, clip(option.text, 80)),
                evidence=(
                    ("options", "%s / %s" % (first.key, option.key)),
                    ("normalised_text", clip(normalised)),
                    ("option_count", str(len(question.options))),
                ),
                suggestion="Delete one duplicate or rewrite it as a distinct distractor.",
            )
        else:
            seen[normalised] = option


@rule(
    rule_id="QL202",
    name="Option contains another option",
    category="options",
    severity="warning",
    summary="One option is a sub-phrase of another option.",
    rationale=(
        "Containment leaks the answer: a test-wise learner can eliminate the nested "
        "option, and the pair often represents two versions of the same idea."
    ),
    params={"min_tokens": 1},
)
def option_containment(context, question, settings) -> Iterator[Issue]:
    minimum = int(param(settings, "min_tokens"))
    options = question.options
    for index, first in enumerate(options):
        for second in options[index + 1 :]:
            if normalize_text(first.text) == normalize_text(second.text):
                continue
            if len(tokens(first.text)) < minimum or len(tokens(second.text)) < minimum:
                continue
            if contains_token_run(first.text, second.text):
                shorter, longer = first, second
            elif contains_token_run(second.text, first.text):
                shorter, longer = second, first
            else:
                continue
            yield Issue(
                message='Option %s ("%s") is contained in option %s ("%s").'
                % (shorter.key, clip(shorter.text, 50), longer.key, clip(longer.text, 70)),
                evidence=(
                    ("contained_option", "%s. %s" % (shorter.key, clip(shorter.text))),
                    ("containing_option", "%s. %s" % (longer.key, clip(longer.text))),
                    ("all_options", join_options(options)),
                ),
                suggestion=(
                    "Rewrite the nested option so it tests a separate misconception; "
                    "avoid repeating the longer option's wording verbatim."
                ),
            )


@rule(
    rule_id="QL203",
    name="Implausible distractors",
    category="options",
    severity="warning",
    summary="Most distractors share no vocabulary with the stem or the correct answer.",
    rationale=(
        "Off-topic distractors can be eliminated without knowing the content, which "
        "inflates scores. Good distractors reuse the item's vocabulary but represent "
        "real misconceptions."
    ),
    params={"min_stem_content_tokens": 6, "zero_overlap_share": 0.5},
)
def implausible_distractors(context, question, settings) -> Iterator[Issue]:
    if not question.is_choice or len(question.options) < 3 or not question.answer_keys:
        return
    minimum = int(param(settings, "min_stem_content_tokens"))
    share = float(param(settings, "zero_overlap_share"))
    stem_tokens = set(content_tokens(question.stem))
    if len(stem_tokens) < minimum:
        return
    correct = [option for option in question.options if option.key in question.answer_keys]
    if not correct:
        return
    correct_tokens = set(chain.from_iterable(content_tokens(text) for text in question.answer_texts))
    if not any(set(content_tokens(option.text)) & stem_tokens for option in correct):
        # If even the key shares nothing with the stem, this heuristic is unsafe.
        return
    distractors = [option for option in question.options if option.key not in question.answer_keys]
    if not distractors:
        return
    off_topic = [
        option
        for option in distractors
        if not (set(content_tokens(option.text)) & (stem_tokens | correct_tokens))
    ]
    if len(off_topic) / len(distractors) < share:
        return
    overlap = sorted(set(content_tokens(" ".join(question.answer_texts))) & stem_tokens)
    yield Issue(
        message="%d of %d distractors share no vocabulary with the stem or the correct answer."
        % (len(off_topic), len(distractors)),
        evidence=(
            ("off_topic_options", ", ".join("%s. %s" % (o.key, clip(o.text, 40)) for o in off_topic)),
            ("stem_keywords", ", ".join(sorted(stem_tokens)[:10])),
            ("key_overlap", ", ".join(overlap) or "(none)"),
        ),
        suggestion=(
            "Replace off-topic options with plausible misconceptions that reuse key "
            "terms from the stem; keep all options in the same semantic domain."
        ),
    )


@rule(
    rule_id="QL204",
    name="Option length cue",
    category="options",
    severity="warning",
    summary="The correct option is much longer than every distractor.",
    rationale=(
        "When the key is the only long option, learners can guess it without knowing "
        "the content. Option length should be roughly balanced across the set."
    ),
    params={"min_ratio": 1.6, "min_absolute_gap": 8.0},
)
def option_length_cue(context, question, settings) -> Iterator[Issue]:
    if len(question.answer_keys) != 1 or len(question.options) < 3:
        return
    correct = question.option_by_key(question.answer_keys[0])
    if correct is None:
        return
    others = [option for option in question.options if option.key != correct.key]
    if not others:
        return
    correct_length = len(correct.text.strip())
    mean_other = sum(len(option.text.strip()) for option in others) / len(others)
    if mean_other <= 0:
        return
    if correct_length <= max(len(option.text.strip()) for option in others):
        return
    ratio = correct_length / mean_other
    gap = correct_length - mean_other
    if ratio < float(param(settings, "min_ratio")):
        return
    if gap < float(param(settings, "min_absolute_gap")):
        return
    yield Issue(
        message="The keyed option is %.1fx longer than the average distractor." % ratio,
        evidence=(
            ("key_option", "%s. %s" % (correct.key, clip(correct.text, 100))),
            ("option_lengths", option_lengths(question.options)),
            ("mean_distractor_length", "%.1f" % mean_other),
            ("ratio", "%.2f" % ratio),
        ),
        suggestion=(
            "Shorten the correct option or add comparable detail to distractors so "
            "length is not a clue."
        ),
    )


@rule(
    rule_id="QL205",
    name="Unusual option count",
    category="options",
    severity="warning",
    summary="The number of options falls outside the expected range for the type.",
    rationale=(
        "Three to five options is the common assessment convention; true/false items "
        "need exactly two. Deviations are not always wrong, but they deserve review."
    ),
    params={"min_options": 3, "max_options": 5},
)
def option_count(context, question, settings) -> Iterator[Issue]:
    if not question.is_choice:
        return
    count = len(question.options)
    if question.type == "true_false":
        if count != 2:
            yield Issue(
                message="True/false question has %d options; exactly 2 are expected." % count,
                evidence=(("question_type", question.type), ("option_count", str(count))),
                suggestion="Provide exactly one true option and one false option.",
            )
        return
    minimum = int(param(settings, "min_options"))
    maximum = int(param(settings, "max_options"))
    if minimum <= count <= maximum:
        return
    yield Issue(
        message="%s question has %d options; expected %d-%d."
        % (question.type.replace("_", " "), count, minimum, maximum),
        evidence=(
            ("question_type", question.type),
            ("option_count", str(count)),
            ("expected_range", "%d-%d" % (minimum, maximum)),
        ),
        suggestion=(
            "Use %d-%d options and ensure each one is a distinct, plausible choice."
            % (minimum, maximum)
        ),
    )


_META_OPTIONS = (
    "all of the above",
    "none of the above",
    "all of these",
    "none of these",
)


@rule(
    rule_id="QL206",
    name="Meta-option present",
    category="options",
    severity="info",
    summary="An 'all/none of the above' style option is used.",
    rationale=(
        "Meta-options encourage guessing strategies and interact badly with "
        "single-choice scoring; many style guides discourage them."
    ),
)
def meta_option(context, question, settings) -> Iterator[Issue]:
    if not question.is_choice:
        return
    for option in question.options:
        if normalize_text(option.text) in _META_OPTIONS:
            yield Issue(
                message='Option %s is a meta-option ("%s").' % (option.key, clip(option.text, 40)),
                evidence=(
                    ("option", "%s. %s" % (option.key, clip(option.text))),
                    ("options", join_options(question.options)),
                ),
                suggestion=(
                    "Replace the meta-option with a content-based distractor, or "
                    "confirm that the local style guide allows it."
                ),
            )


@rule(
    rule_id="QL207",
    name="Empty option",
    category="options",
    severity="error",
    summary="An option has no text.",
    rationale=(
        "An empty choice is unanswerable and usually indicates a broken import or a "
        "placeholder that was never filled in."
    ),
)
def empty_option(context, question, settings) -> Iterator[Issue]:
    for option in question.options:
        if option.text.strip():
            continue
        yield Issue(
            message="Option %s is empty." % option.key,
            evidence=(
                ("option_key", option.key),
                ("option_position", str(option.index + 1)),
                ("option_count", str(len(question.options))),
            ),
            suggestion="Fill in the option text or remove the option and renumber the key.",
        )
