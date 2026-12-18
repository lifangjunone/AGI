"""Rule catalogue primitives.

Rules register themselves declaratively so the CLI and reports can explain
every check without reading the implementation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

__all__ = [
    "SEVERITIES",
    "SEVERITY_RANK",
    "Issue",
    "RuleSpec",
    "REGISTRY",
    "rule",
    "ensure_rules_loaded",
    "get_rule",
    "list_rules",
]

SEVERITIES: Tuple[str, ...] = ("error", "warning", "info")
SEVERITY_RANK: Dict[str, int] = {"error": 0, "warning": 1, "info": 2}

CheckFn = Callable[[Any, Any, Any], Iterable["Issue"]]


@dataclass(frozen=True)
class Issue:
    message: str
    evidence: Tuple[Tuple[str, str], ...] = ()
    suggestion: str = ""
    severity: Optional[str] = None


@dataclass(frozen=True)
class RuleSpec:
    id: str
    name: str
    category: str
    default_severity: str
    summary: str
    rationale: str
    params: Dict[str, Any] = field(default_factory=dict)
    check: Optional[CheckFn] = None


REGISTRY: Dict[str, RuleSpec] = {}
_LOADED = False


def rule(
    rule_id: str,
    name: str,
    category: str,
    severity: str,
    summary: str,
    rationale: str,
    params: Optional[Dict[str, Any]] = None,
) -> Callable[[CheckFn], CheckFn]:
    if severity not in SEVERITIES:
        raise ValueError("invalid default severity %r for %s" % (severity, rule_id))

    def decorator(func: CheckFn) -> CheckFn:
        if rule_id in REGISTRY:
            raise ValueError("duplicate rule id %s" % rule_id)
        REGISTRY[rule_id] = RuleSpec(
            id=rule_id,
            name=name,
            category=category,
            default_severity=severity,
            summary=summary,
            rationale=rationale,
            params=dict(params or {}),
            check=func,
        )
        return func

    return decorator


def ensure_rules_loaded() -> None:
    """Import the rule modules exactly once (lazy to avoid import cycles)."""
    global _LOADED
    if _LOADED:
        return
    from . import rules  # noqa: F401  (import side effect: registration)

    _LOADED = True


def list_rules() -> List[RuleSpec]:
    ensure_rules_loaded()
    return sorted(REGISTRY.values(), key=lambda spec: spec.id)


def get_rule(rule_id: str) -> RuleSpec:
    ensure_rules_loaded()
    return REGISTRY[rule_id]
