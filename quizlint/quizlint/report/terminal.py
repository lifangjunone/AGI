"""Human-readable terminal report with optional ANSI colour."""

from __future__ import annotations

import textwrap
from dataclasses import dataclass
from typing import Dict, List, Optional

from .. import __version__
from ..engine import Finding, LintResult
from ..registry import SEVERITIES

__all__ = ["TerminalOptions", "render_terminal"]

_RESET = "\x1b[0m"
_BOLD = "\x1b[1m"
_DIM = "\x1b[2m"
_RED = "\x1b[31m"
_GREEN = "\x1b[32m"
_YELLOW = "\x1b[33m"
_BLUE = "\x1b[34m"
_CYAN = "\x1b[36m"

_SEVERITY_STYLE = {
    "error": ("ERROR", _RED + _BOLD),
    "warning": ("WARN", _YELLOW + _BOLD),
    "info": ("INFO", _CYAN + _BOLD),
}
_SEVERITY_TITLE = {"error": "ERRORS", "warning": "WARNINGS", "info": "INFO"}


@dataclass
class TerminalOptions:
    color: bool = True
    group_by: str = "severity"
    show_evidence: bool = True
    quiet: bool = False


class _Palette:
    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled

    def paint(self, text: str, *codes: str) -> str:
        if not self.enabled or not codes:
            return text
        return "".join(codes) + text + _RESET


def _score_colour(value: float) -> str:
    if value >= 90:
        return _GREEN + _BOLD
    if value >= 70:
        return _YELLOW + _BOLD
    return _RED + _BOLD


def _bar(value: float, width: int = 28) -> str:
    filled = int(round(width * max(0.0, min(100.0, value)) / 100.0))
    return "\u2588" * filled + "\u2591" * (width - filled)


def _wrap(prefix: str, text: str, palette: _Palette, width: int = 100, colour: str = "") -> str:
    lines = textwrap.wrap(
        " ".join(str(text).split()),
        width=max(20, width - len(prefix)),
        break_long_words=True,
        break_on_hyphens=False,
    ) or [""]
    rendered = [palette.paint(lines[0], colour) if colour else lines[0]]
    return "\n".join([prefix + rendered[0]] + [" " * len(prefix) + line for line in rendered[1:]])


def _question_label(finding: Finding, result: LintResult) -> str:
    question = next(
        (item for item in result.bank.questions if item.index == finding.question_index), None
    )
    label = "#%d %s" % (finding.question_index, finding.question_id)
    if question is not None:
        stem = " ".join(question.stem.split())
        if stem:
            if len(stem) > 72:
                stem = stem[:69].rstrip() + "\u2026"
            label += "  " + stem
    return label


def _render_finding(finding: Finding, result: LintResult, palette: _Palette, options: TerminalOptions) -> List[str]:
    label, colour = _SEVERITY_STYLE[finding.severity]
    badge = palette.paint(label, colour)
    head = "  %s  %s  %s" % (badge, palette.paint(finding.rule_id, _BOLD), finding.rule_name)
    lines = [head]
    lines.append(_wrap("         ", _question_label(finding, result), palette, colour=_DIM))
    lines.append(_wrap("         ", finding.message, palette))
    if options.show_evidence and finding.evidence:
        labels = [evidence_label for evidence_label, _ in finding.evidence]
        width = min(max(len(item) for item in labels) + 2, 24)
        for evidence_label, value in finding.evidence:
            prefix = "         " + (evidence_label + " ").ljust(width)
            lines.append(_wrap(prefix, value, palette, colour=_DIM))
    if finding.suggestion:
        prefix = "         " + "fix".ljust(min(24, 6))
        lines.append(_wrap(prefix, finding.suggestion, palette, colour=_GREEN))
    return lines


def _render_by_severity(result: LintResult, palette: _Palette, options: TerminalOptions) -> List[str]:
    lines: List[str] = []
    for severity in SEVERITIES:
        group = [finding for finding in result.findings if finding.severity == severity]
        if not group:
            continue
        label, colour = _SEVERITY_STYLE[severity]
        title = "%s (%d)" % (_SEVERITY_TITLE[severity], len(group))
        lines.append(palette.paint(title, colour))
        lines.append(palette.paint("-" * min(len(title) + 6, 96), _DIM))
        for finding in group:
            lines.extend(_render_finding(finding, result, palette, options))
            lines.append("")
    return lines


def _render_by_question(result: LintResult, palette: _Palette, options: TerminalOptions) -> List[str]:
    lines: List[str] = []
    for summary in result.by_question:
        if not summary.finding_count:
            continue
        question = next(item for item in result.bank.questions if item.index == summary.index)
        head = "QUESTION #%d  %s  [%s]  %d finding%s" % (
            summary.index,
            summary.id,
            summary.type.replace("_", " "),
            summary.finding_count,
            "" if summary.finding_count == 1 else "s",
        )
        lines.append(palette.paint(head, _BOLD))
        if question.stem:
            lines.append(_wrap("  ", question.stem, palette, colour=_DIM))
        lines.append(palette.paint("-" * min(len(head), 96), _DIM))
        for finding in [item for item in result.findings if item.question_index == summary.index]:
            lines.extend(_render_finding(finding, result, palette, options))
            lines.append("")
    return lines


def _render_rule_summary(result: LintResult, palette: _Palette) -> List[str]:
    if not result.by_rule:
        return []
    lines = [palette.paint("RULES TRIGGERED (%d)" % len(result.by_rule), _BOLD), palette.paint("-" * 30, _DIM)]
    id_width = max(len(item.rule_id) for item in result.by_rule)
    name_width = min(max(len(item.name) for item in result.by_rule), 44)
    for item in result.by_rule:
        _, colour = _SEVERITY_STYLE[item.severity]
        lines.append(
            "  %s  %s  %s  %s"
            % (
                palette.paint(item.rule_id.ljust(id_width), colour),
                item.name[:name_width].ljust(name_width),
                item.category.ljust(13),
                str(item.count).rjust(3),
            )
        )
    return lines


def render_terminal(result: LintResult, options: Optional[TerminalOptions] = None) -> str:
    options = options or TerminalOptions()
    palette = _Palette(options.color)
    bank = result.bank
    counts = result.summary["by_severity"]
    total = result.summary["findings"]

    if options.quiet:
        return "%s: %d findings (%d error, %d warning, %d info), score %.1f/100 (%s)\n" % (
            bank.path,
            total,
            counts["error"],
            counts["warning"],
            counts["info"],
            result.score.value,
            result.score.grade,
        )

    lines: List[str] = []
    lines.append(
        palette.paint("QuizLint %s" % __version__, _BOLD)
        + palette.paint("  |  deterministic quiz-bank QA", _DIM)
    )
    lines.append("")
    lines.append("%s %s" % (palette.paint("Bank", _DIM), bank.path))
    lines.append("%s %s" % (palette.paint("Title", _DIM), bank.title))
    lines.append(
        "%s %d (%s)   %s %s"
        % (
            palette.paint("Questions", _DIM),
            len(bank.questions),
            bank.format,
            palette.paint("Language", _DIM),
            bank.language,
        )
    )
    score_line = "%s %.1f/100  %s  grade %s" % (
        palette.paint("Score", _BOLD),
        result.score.value,
        palette.paint(_bar(result.score.value), _score_colour(result.score.value)),
        result.score.grade,
    )
    lines.append(score_line)
    lines.append(
        "%s %d error, %d warning, %d info  (%d total)   %s %d/%d clean"
        % (
            palette.paint("Findings", _BOLD),
            counts["error"],
            counts["warning"],
            counts["info"],
            total,
            palette.paint("Questions", _DIM),
            result.summary["clean_questions"],
            len(bank.questions),
        )
    )
    lines.append(palette.paint("=" * 96, _DIM))

    if not result.findings:
        lines.append("")
        lines.append(palette.paint("No findings. This bank is ship-ready.", _GREEN + _BOLD))
        lines.append("Score %.1f/100 (grade %s)." % (result.score.value, result.score.grade))
        lines.append("")
        return "\n".join(lines) + "\n"

    lines.append("")
    if options.group_by == "question":
        lines.extend(_render_by_question(result, palette, options))
    else:
        lines.extend(_render_by_severity(result, palette, options))

    summary = _render_rule_summary(result, palette)
    if summary:
        lines.extend(summary)
        lines.append("")

    gate = "FAIL" if counts["error"] else ("REVIEW" if counts["warning"] else "PASS")
    gate_colour = _RED if gate == "FAIL" else (_YELLOW if gate == "REVIEW" else _GREEN)
    lines.append(
        "%s  score %.1f/100 (grade %s)  |  %d errors, %d warnings, %d info"
        % (
            palette.paint("Quality gate: %s" % gate, gate_colour + _BOLD),
            result.score.value,
            result.score.grade,
            counts["error"],
            counts["warning"],
            counts["info"],
        )
    )
    lines.append(palette.paint("Generated %s in %.1f ms" % (result.generated_at, result.elapsed_ms), _DIM))
    return "\n".join(lines) + "\n"
