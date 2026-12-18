"""SARIF 2.1.0 export for CI code-scanning integrations."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

from . import __version__
from .models import Finding, ScanResult
from .rules import rule_catalog

SARIF_SCHEMA = "https://docs.oasis-open.org/sarif/sarif/v2.1.0/cs01/schemas/sarif-schema-2.1.0.json"


def _artifact_location(path: str, base: Path) -> dict[str, Any]:
    candidate = Path(path)
    try:
        relative = candidate.resolve().relative_to(base.resolve()).as_posix()
        return {"uri": quote(relative, safe="/"), "uriBaseId": "%SRCROOT%"}
    except ValueError:
        return {"uri": candidate.resolve().as_uri()}


def _rule_descriptor(rule_id: str, rule) -> dict[str, Any]:
    help_markdown = f"**{rule.title}**\n\n{rule.description}\n\n**Remediation:** {rule.remediation}"
    return {
        "id": rule_id,
        "name": rule_id,
        "shortDescription": {"text": rule.title},
        "fullDescription": {"text": rule.description},
        "help": {"text": f"{rule.description}\n\nRemediation: {rule.remediation}", "markdown": help_markdown},
        "defaultConfiguration": {"level": rule.severity.sarif_level},
        "properties": {
            "category": rule.category,
            "tags": list(rule.tags),
            "security-severity": f"{rule.severity.security_score:.1f}",
        },
    }


def _result(finding: Finding, rule_index: dict[str, int], base: Path) -> dict[str, Any]:
    location = _artifact_location(finding.file, base) if finding.file else None
    physical: dict[str, Any] = {}
    if location:
        physical["artifactLocation"] = location
        if finding.line:
            physical["region"] = {"startLine": max(1, int(finding.line))}
    result: dict[str, Any] = {
        "ruleId": finding.rule_id,
        "ruleIndex": rule_index[finding.rule_id],
        "level": finding.severity.sarif_level,
        "kind": "informational" if finding.severity.value == "info" else "fail",
        "message": {"text": finding.message},
        "partialFingerprints": {"mcpSentinelFingerprint": finding.fingerprint},
        "properties": {
            "severity": finding.severity.value,
            "category": finding.category,
            "server": finding.server,
            "tool": finding.tool,
            "evidence": finding.evidence,
            "remediation": finding.remediation,
            "tags": list(finding.tags),
        },
    }
    if physical:
        result["locations"] = [{"physicalLocation": physical}]
    return result


def to_sarif(result: ScanResult, *, base_dir: str | Path | None = None) -> dict[str, Any]:
    base = Path(base_dir) if base_dir else Path.cwd()
    catalog = rule_catalog()
    rule_index = {rule.id: index for index, rule in enumerate(catalog)}
    runs = {
        "tool": {
            "driver": {
                "name": "MCP Sentinel",
                "fullName": "MCP Sentinel - MCP server security scanner",
                "version": __version__,
                "semanticVersion": __version__,
                "rules": [_rule_descriptor(rule.id, rule) for rule in catalog],
            }
        },
        "originalUriBaseIds": {"%SRCROOT%": {"uri": base.resolve().as_uri() + "/"}},
        "results": [_result(finding, rule_index, base) for finding in result.findings],
        "invocations": [
            {
                "executionSuccessful": not result.errors,
                "endTimeUtc": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
                "toolExecutionNotifications": [
                    {"level": "error", "message": {"text": error}} for error in result.errors
                ],
            }
        ],
        "properties": {
            "configDigest": result.config_digest,
            "counts": result.counts(),
            "servers": len(result.servers),
            "targets": result.targets,
        },
    }
    return {
        "$schema": SARIF_SCHEMA,
        "version": "2.1.0",
        "runs": [runs],
    }


def write_sarif(result: ScanResult, path: str | Path, *, base_dir: str | Path | None = None) -> Path:
    import json

    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(to_sarif(result, base_dir=base_dir), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return destination
