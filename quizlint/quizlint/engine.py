"""Lint engine: runs configured rules and assembles a result object."""

from __future__ import annotations

import traceback
from dataclasses import dataclass, field
from datetime import datetime, timezone
from time import perf_counter
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .config import Config, RuleSettings
from .model import Bank, Question
from .registry import SEVERITIES, SEVERITY_RANK, Issue, RuleSpec, list_rules
from .scoring import Score, compute_score
from .textutil import normalize_stem

__all__ = ["Finding", "LintContext", "LintResult", "lint_bank"]


@dataclass(frozen=True)
class Finding:
    rule_id: str
    rule_name: str
    category: str
    severity: str
    message: str
    question_index: int
    question_id: str
    evidence: Tuple[Tuple[str, str], ...] = ()
    suggestion: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "rule_name": self.rule_name,
            "category": self.category,
            "severity": self.severity,
            "message": self.message,
            "question": {"index": self.question_index, "id": self.question_id},
            "evidence": [{"label": label, "value": value} for label, value in self.evidence],
            "suggestion": self.suggestion,
        }


@dataclass
class LintContext:
    bank: Bank
    config: Config
    id_groups: Dict[str, List[Question]] = field(default_factory=dict)
    stem_groups: Dict[str, List[Question]] = field(default_factory=dict)

    @classmethod
    def build(cls, bank: Bank, config: Config) -> "LintContext":
        context = cls(bank=bank, config=config)
        for question in bank.questions:
            context.id_groups.setdefault(question.id.casefold(), []).append(question)
            if question.stem and not question.malformed:
                context.stem_groups.setdefault(normalize_stem(question.stem), []).append(question)
        return context


@dataclass
class QuestionSummary:
    index: int
    id: str
    type: str
    stem: str
    counts: Dict[str, int]
    score: float
    status: str
    rule_ids: List[str]
    finding_count: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "index": self.index,
            "id": self.id,
            "type": self.type,
            "stem": self.stem,
            "score": self.score,
            "status": self.status,
            "finding_count": self.finding_count,
            "by_severity": dict(self.counts),
            "rules": list(self.rule_ids),
        }


@dataclass
class RuleSummary:
    rule_id: str
    name: str
    category: str
    severity: str
    count: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "name": self.name,
            "category": self.category,
            "severity": self.severity,
            "count": self.count,
        }


@dataclass
class LintResult:
    bank: Bank
    findings: List[Finding]
    config: Config
    score: Score
    summary: Dict[str, Any]
    by_question: List[QuestionSummary]
    by_rule: List[RuleSummary]
    generated_at: str
    elapsed_ms: float

    def has_severity(self, level: str) -> bool:
        return any(finding.severity == level for finding in self.findings)

    def exit_code(self, fail_on: str = "error") -> int:
        if fail_on == "none":
            return 0
        if fail_on == "warning":
            return 1 if any(f.severity in ("error", "warning") for f in self.findings) else 0
        return 1 if self.has_severity("error") else 0


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _normalise_issue(issue: Issue, rule: RuleSpec, settings: RuleSettings) -> Issue:
    severity = issue.severity or settings.severity
    if severity not in SEVERITIES:
        severity = settings.severity
    return Issue(
        message=issue.message,
        evidence=tuple(
            (str(label), str(value)) for label, value in issue.evidence if value is not None
        ),
        suggestion=issue.suggestion,
        severity=severity,
    )


def lint_bank(bank: Bank, config: Optional[Config] = None, generated_at: Optional[str] = None) -> LintResult:
    from .config import default_config

    active_config = config or default_config()
    context = LintContext.build(bank, active_config)
    started = perf_counter()
    findings: List[Finding] = []

    for question in bank.questions:
        for settings in active_config.active_rules():
            spec = settings.spec
            if question.malformed and spec.id != "QL001":
                continue
            if active_config.is_ignored(spec.id, question.id):
                continue
            if spec.check is None:
                continue
            try:
                issues = list(spec.check(context, question, settings))
            except Exception as exc:  # pragma: no cover - defensive
                where = traceback.format_exception_only(type(exc), exc)[-1].strip()
                findings.append(
                    Finding(
                        rule_id="QL000",
                        rule_name="Internal rule failure",
                        category="internal",
                        severity="error",
                        message="Rule %s crashed while checking this question: %s" % (spec.id, where),
                        question_index=question.index,
                        question_id=question.id,
                        evidence=(("rule", spec.id), ("exception", where)),
                        suggestion="This is a QuizLint bug; please report it with the bank file.",
                    )
                )
                continue
            for issue in issues:
                normalised = _normalise_issue(issue, spec, settings)
                findings.append(
                    Finding(
                        rule_id=spec.id,
                        rule_name=spec.name,
                        category=spec.category,
                        severity=normalised.severity or settings.severity,
                        message=normalised.message,
                        question_index=question.index,
                        question_id=question.id,
                        evidence=normalised.evidence,
                        suggestion=normalised.suggestion,
                    )
                )

    findings.sort(key=lambda item: (SEVERITY_RANK[item.severity], item.question_index, item.rule_id, item.message))

    weights = active_config.weights
    budget = active_config.budget_per_question
    score = compute_score(findings, len(bank.questions), weights, budget)

    counts = {level: 0 for level in SEVERITIES}
    category_counts: Dict[str, int] = {}
    for finding in findings:
        counts[finding.severity] += 1
        category_counts[finding.category] = category_counts.get(finding.category, 0) + 1

    by_question: List[QuestionSummary] = []
    for question in bank.questions:
        question_findings = [finding for finding in findings if finding.question_index == question.index]
        question_counts = {level: 0 for level in SEVERITIES}
        for finding in question_findings:
            question_counts[finding.severity] += 1
        penalty = sum(weights[finding.severity] for finding in question_findings)
        question_score = round(max(0.0, 100.0 - (penalty / budget) * 100.0), 1) if budget > 0 else 0.0
        if question_counts["error"]:
            status = "error"
        elif question_counts["warning"]:
            status = "warning"
        elif question_counts["info"]:
            status = "info"
        else:
            status = "clean"
        by_question.append(
            QuestionSummary(
                index=question.index,
                id=question.id,
                type=question.type,
                stem=question.stem,
                counts=question_counts,
                score=question_score,
                status=status,
                rule_ids=sorted({finding.rule_id for finding in question_findings}),
                finding_count=len(question_findings),
            )
        )

    rule_lookup = {spec.id: spec for spec in list_rules()}
    by_rule: List[RuleSummary] = []
    for rule_id in sorted({finding.rule_id for finding in findings}):
        rule_findings = [finding for finding in findings if finding.rule_id == rule_id]
        if rule_id == "QL000":
            name, category = "Internal rule failure", "internal"
        else:
            spec = rule_lookup[rule_id]
            name, category = spec.name, spec.category
        severity = min((finding.severity for finding in rule_findings), key=lambda level: SEVERITY_RANK[level])
        by_rule.append(
            RuleSummary(
                rule_id=rule_id,
                name=name,
                category=category,
                severity=severity,
                count=len(rule_findings),
            )
        )

    clean_questions = sum(1 for summary in by_question if summary.finding_count == 0)
    summary = {
        "questions": len(bank.questions),
        "findings": len(findings),
        "by_severity": counts,
        "by_category": dict(sorted(category_counts.items())),
        "clean_questions": clean_questions,
        "questions_with_findings": len(bank.questions) - clean_questions,
        "rules_triggered": len(by_rule),
        "malformed_questions": sum(1 for question in bank.questions if question.malformed),
        "ignored_entries": len(active_config.ignore),
    }

    return LintResult(
        bank=bank,
        findings=findings,
        config=active_config,
        score=score,
        summary=summary,
        by_question=by_question,
        by_rule=by_rule,
        generated_at=generated_at or _utc_now(),
        elapsed_ms=round((perf_counter() - started) * 1000.0, 2),
    )
