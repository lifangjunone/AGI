"""Shared formatting helpers for rule implementations."""

from __future__ import annotations

from typing import Any, Iterable, Sequence

from ..model import Option, Question


def clip(value: Any, limit: int = 160) -> str:
    text = " ".join(str(value).split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "\u2026"


def join_options(options: Sequence[Option], limit: int = 160) -> str:
    return clip(" | ".join("%s. %s" % (option.key, clip(option.text, 48)) for option in options), limit)


def option_lengths(options: Sequence[Option]) -> str:
    return ", ".join("%s=%d" % (option.key, len(option.text.strip())) for option in options)


def answer_keys_text(question: Question) -> str:
    return ", ".join(question.answer_keys) if question.answer_keys else "(none)"


def raw_answer_text(question: Question) -> str:
    return clip(repr(question.answer_raw), 120)


def param(settings: Any, name: str) -> Any:
    return settings.params[name]


def unique(values: Iterable[str]) -> list:
    seen = set()
    result = []
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result
