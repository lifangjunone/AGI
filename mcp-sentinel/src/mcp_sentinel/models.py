"""Shared data structures for MCP Sentinel."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Iterable


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"

    @property
    def rank(self) -> int:
        return _SEVERITY_RANK[self]

    @property
    def sarif_level(self) -> str:
        if self in (Severity.CRITICAL, Severity.HIGH):
            return "error"
        if self is Severity.MEDIUM:
            return "warning"
        return "note"

    @property
    def security_score(self) -> float:
        """Score used by GitHub code scanning (0-10)."""
        return {
            Severity.CRITICAL: 9.5,
            Severity.HIGH: 8.0,
            Severity.MEDIUM: 5.5,
            Severity.LOW: 3.0,
            Severity.INFO: 0.0,
        }[self]

    @classmethod
    def coerce(cls, value: str | "Severity") -> "Severity":
        if isinstance(value, Severity):
            return value
        try:
            return cls(str(value).strip().lower())
        except ValueError as exc:  # pragma: no cover - argparse protects us
            raise ValueError(f"unknown severity: {value!r}") from exc


SEVERITY_ORDER: tuple[Severity, ...] = (
    Severity.CRITICAL,
    Severity.HIGH,
    Severity.MEDIUM,
    Severity.LOW,
    Severity.INFO,
)
_SEVERITY_RANK = {severity: len(SEVERITY_ORDER) - index for index, severity in enumerate(SEVERITY_ORDER)}


def canonical_json(value: Any) -> str:
    """Deterministic JSON used for every hash in the project."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_text(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_obj(value: Any) -> str:
    return sha256_text(canonical_json(value))


@dataclass
class ToolSpec:
    """A tool exposed by an MCP server."""

    name: str
    description: str = ""
    input_schema: dict[str, Any] | None = None
    annotations: dict[str, Any] = field(default_factory=dict)
    server: str = ""
    source_file: str = ""
    line: int = 0

    def canonical(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": self.input_schema,
            "annotations": self.annotations,
        }

    def hash(self) -> str:
        return sha256_obj(self.canonical())

    def description_hash(self) -> str:
        return sha256_text(self.description)

    def schema_hash(self) -> str:
        return sha256_obj(self.input_schema)

    @classmethod
    def from_raw(
        cls,
        raw: dict[str, Any],
        *,
        server: str = "",
        source_file: str = "",
        line: int = 0,
    ) -> "ToolSpec":
        schema = raw.get("inputSchema", raw.get("input_schema"))
        annotations = raw.get("annotations")
        return cls(
            name=str(raw.get("name", "<unnamed>")),
            description=str(raw.get("description") or ""),
            input_schema=schema if isinstance(schema, dict) else None,
            annotations=annotations if isinstance(annotations, dict) else {},
            server=server,
            source_file=source_file,
            line=line,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": self.input_schema,
            "annotations": self.annotations,
        }


@dataclass
class ServerSpec:
    """A normalized MCP server definition from a client configuration."""

    name: str
    source_file: str
    transport: str = "stdio"
    command: str | None = None
    args: list[str] = field(default_factory=list)
    env: dict[str, str] = field(default_factory=dict)
    cwd: str | None = None
    url: str | None = None
    headers: dict[str, str] = field(default_factory=dict)
    instructions: str = ""
    tools: list[ToolSpec] = field(default_factory=list)
    line: int = 0
    probed: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def is_stdio(self) -> bool:
        return self.transport == "stdio"

    @property
    def env_keys(self) -> list[str]:
        return sorted(self.env)

    def tool_by_name(self, name: str) -> ToolSpec | None:
        for tool in self.tools:
            if tool.name == name:
                return tool
        return None


@dataclass
class Finding:
    """A single graded security finding."""

    rule_id: str
    severity: Severity
    title: str
    message: str
    category: str = "security"
    server: str = ""
    tool: str = ""
    file: str = ""
    line: int = 0
    evidence: str = ""
    remediation: str = ""
    tags: tuple[str, ...] = ()
    fingerprint: str = ""

    def __post_init__(self) -> None:
        if not self.fingerprint:
            seed = "|".join(
                [
                    self.rule_id,
                    self.server,
                    self.tool,
                    " ".join(self.evidence.lower().split()),
                ]
            )
            self.fingerprint = "mcp-" + hashlib.sha256(seed.encode("utf-8")).hexdigest()[:16]

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "severity": self.severity.value,
            "title": self.title,
            "message": self.message,
            "category": self.category,
            "server": self.server,
            "tool": self.tool,
            "file": self.file,
            "line": self.line,
            "evidence": self.evidence,
            "remediation": self.remediation,
            "tags": list(self.tags),
            "fingerprint": self.fingerprint,
        }


@dataclass
class ScanResult:
    """Aggregated result of scanning one or more configuration files."""

    findings: list[Finding] = field(default_factory=list)
    servers: list[ServerSpec] = field(default_factory=list)
    files: list[str] = field(default_factory=list)
    config_digest: str = ""
    started_at: str = ""
    duration_ms: int = 0
    targets: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    lockfile: str | None = None

    def counts(self) -> dict[str, int]:
        counts = {severity.value: 0 for severity in SEVERITY_ORDER}
        for finding in self.findings:
            counts[finding.severity.value] += 1
        counts["total"] = len(self.findings)
        return counts

    def max_severity(self) -> Severity | None:
        if not self.findings:
            return None
        return max((finding.severity for finding in self.findings), key=lambda item: item.rank)

    def gate_failed(self, threshold: Severity | None) -> bool:
        if threshold is None:
            return False
        return any(finding.severity.rank >= threshold.rank for finding in self.findings)

    def findings_for(self, server: str) -> Iterable[Finding]:
        return (finding for finding in self.findings if finding.server == server)

    def to_dict(self) -> dict[str, Any]:
        # Imported lazily to keep the core models free of rule-engine imports.
        from .rules import redact_text

        return {
            "tool": "mcp-sentinel",
            "schema_version": 1,
            "started_at": self.started_at,
            "duration_ms": self.duration_ms,
            "targets": self.targets,
            "files": self.files,
            "config_digest": self.config_digest,
            "counts": self.counts(),
            "max_severity": self.max_severity().value if self.max_severity() else None,
            "servers": [
                {
                    "name": server.name,
                    "source_file": server.source_file,
                    "transport": server.transport,
                    "command": redact_text(server.command or "") or None,
                    "args": [redact_text(argument) for argument in server.args],
                    "env_keys": server.env_keys,
                    "url": redact_text(server.url or "") or None,
                    "cwd": server.cwd,
                    "tool_count": len(server.tools),
                    "tools": [tool.name for tool in server.tools],
                    "probed": server.probed,
                }
                for server in self.servers
            ],
            "errors": [redact_text(error) for error in self.errors],
            "findings": [finding.to_dict() for finding in self.findings],
        }
