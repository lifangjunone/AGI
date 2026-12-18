"""Shared helpers for the MCP Sentinel test suite."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "fixtures"
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from mcp_sentinel.config import load_configs  # noqa: E402


def load_servers(*relative_paths: str):
    documents, digest = load_configs([str(FIXTURES / path) for path in relative_paths])
    return [server for document in documents for server in document.servers], documents, digest


def rule_ids(findings) -> set[str]:
    return {finding.rule_id for finding in findings}


def findings_by_rule(findings, rule_id: str):
    return [finding for finding in findings if finding.rule_id == rule_id]
