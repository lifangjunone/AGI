"""Deterministic lockfile generation and drift / tamper verification.

The lockfile stores *hashes* of environment values and header values, never the
raw secrets, so it is safe to commit to a repository. Each server record is
self-sealing (``recordHash``) and the set of records is sealed by ``integrity``.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import __version__
from .config import display_path
from .deps import detect_package
from .models import ServerSpec, Severity, sha256_obj, sha256_text
from .rules import redact_text

LOCKFILE_VERSION = 1
DEFAULT_LOCKFILE = ".mcp-sentinel.lock.json"


class LockfileError(Exception):
    """Raised when a lockfile is missing, unreadable or structurally invalid."""


@dataclass
class Drift:
    kind: str
    server: str
    severity: Severity
    detail: str
    tool: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "server": self.server,
            "tool": self.tool,
            "severity": self.severity.value,
            "detail": self.detail,
        }


def _hashed_values(values: dict[str, str]) -> dict[str, str]:
    return {key: sha256_text(value) for key, value in sorted(values.items())}


def _source_record(server: ServerSpec) -> dict[str, Any] | None:
    ref = detect_package(server)
    if ref is None:
        return None
    return {
        "ecosystem": ref.ecosystem,
        "name": ref.name,
        "version": ref.version,
        "pinning": ref.pinning,
        "registry": ref.registry,
        "label": ref.label(),
    }


def build_server_record(server: ServerSpec) -> dict[str, Any]:
    tools = {
        tool.name: {
            "descriptionHash": tool.description_hash(),
            "schemaHash": tool.schema_hash(),
            "hash": tool.hash(),
        }
        for tool in sorted(server.tools, key=lambda item: item.name)
    }
    args_hash = sha256_obj(server.args)
    url_hash = sha256_text(server.url or "")
    env_hashes = _hashed_values(server.env)
    header_hashes = _hashed_values(server.headers)
    source = _source_record(server)

    identity = {
        "name": server.name,
        "transport": server.transport,
        "command": server.command,
        "argsHash": args_hash,
        "cwd": server.cwd,
        "urlHash": url_hash,
        "env": env_hashes,
        "headers": header_hashes,
        "tools": {name: entry["hash"] for name, entry in tools.items()},
        "source": source,
    }

    record: dict[str, Any] = {
        "name": server.name,
        "transport": server.transport,
        "command": redact_text(server.command or "") or None,
        "args": [redact_text(arg) for arg in server.args],
        "argsHash": args_hash,
        "cwd": server.cwd,
        "url": redact_text(server.url or "") or None,
        "urlHash": url_hash,
        "envKeys": sorted(server.env),
        "envValueHashes": env_hashes,
        "headerKeys": sorted(server.headers),
        "headerValueHashes": header_hashes,
        "source": source,
        "toolCount": len(tools),
        "tools": tools,
        "serverHash": sha256_obj(identity),
    }
    record["recordHash"] = sha256_obj(record)
    return record


def build_lockfile(
    servers: list[ServerSpec],
    config_digest: str,
    targets: list[str],
    *,
    generated_at: str | None = None,
) -> dict[str, Any]:
    records = {server.name: build_server_record(server) for server in sorted(servers, key=lambda item: item.name)}
    document: dict[str, Any] = {
        "lockfileVersion": LOCKFILE_VERSION,
        "generatedAt": generated_at or datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "tool": {"name": "mcp-sentinel", "version": __version__},
        "configDigest": config_digest,
        "targets": sorted(set(targets)),
        "serverCount": len(records),
        "toolCount": sum(record["toolCount"] for record in records.values()),
        "servers": records,
    }
    document["integrity"] = sha256_obj({name: record["recordHash"] for name, record in records.items()})
    return document


def write_lockfile(document: dict[str, Any], path: str | Path) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return destination


def read_lockfile(path: str | Path) -> dict[str, Any]:
    source = Path(path)
    if not source.exists():
        raise LockfileError(f"lockfile not found: {source}")
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise LockfileError(f"{source}: invalid JSON at line {exc.lineno}: {exc.msg}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("servers"), dict):
        raise LockfileError(f"{source}: not a MCP Sentinel lockfile (missing servers object)")
    version = data.get("lockfileVersion")
    if version != LOCKFILE_VERSION:
        raise LockfileError(f"{source}: unsupported lockfileVersion {version!r} (expected {LOCKFILE_VERSION})")
    return data


def _server_field_changes(stored: dict[str, Any], current: dict[str, Any]) -> list[str]:
    changed: list[str] = []
    for field in ("transport", "command", "cwd", "url", "source"):
        if stored.get(field) != current.get(field):
            changed.append(field)
    for label, key in (("launch arguments", "argsHash"), ("url", "urlHash")):
        if stored.get(key) != current.get(key):
            changed.append(label)
    if stored.get("envKeys") != current.get("envKeys"):
        added = sorted(set(current.get("envKeys", [])) - set(stored.get("envKeys", [])))
        removed = sorted(set(stored.get("envKeys", [])) - set(current.get("envKeys", [])))
        detail = []
        if added:
            detail.append("added " + ", ".join(added))
        if removed:
            detail.append("removed " + ", ".join(removed))
        changed.append("env keys (" + "; ".join(detail) + ")")
    else:
        env_changes = [
            key
            for key, value in current.get("envValueHashes", {}).items()
            if stored.get("envValueHashes", {}).get(key) != value
        ]
        if env_changes:
            changed.append("env values (" + ", ".join(sorted(env_changes)) + ")")
    if stored.get("headerKeys") != current.get("headerKeys"):
        changed.append("header keys")
    else:
        header_changes = [
            key
            for key, value in current.get("headerValueHashes", {}).items()
            if stored.get("headerValueHashes", {}).get(key) != value
        ]
        if header_changes:
            changed.append("header values (" + ", ".join(sorted(header_changes)) + ")")
    return changed


def verify_lockfile(servers: list[ServerSpec], lock_data: dict[str, Any]) -> list[Drift]:
    drifts: list[Drift] = []
    stored_servers: dict[str, Any] = lock_data.get("servers", {})

    expected_integrity = sha256_obj(
        {name: record.get("recordHash") for name, record in stored_servers.items() if isinstance(record, dict)}
    )
    if lock_data.get("integrity") != expected_integrity:
        drifts.append(
            Drift(
                "lockfile_integrity_mismatch",
                "",
                Severity.CRITICAL,
                "the top-level integrity seal does not match the server records; the lockfile was edited outside mcp-sentinel",
            )
        )

    for name, record in stored_servers.items():
        if not isinstance(record, dict):
            continue
        payload = {key: value for key, value in record.items() if key != "recordHash"}
        if record.get("recordHash") != sha256_obj(payload):
            drifts.append(
                Drift(
                    "record_tampered",
                    name,
                    Severity.CRITICAL,
                    "recordHash does not match the stored record; this server entry was modified by hand",
                )
            )

    current_records = {server.name: build_server_record(server) for server in servers}
    stored_names = set(stored_servers)
    current_names = set(current_records)

    for name in sorted(stored_names - current_names):
        record = stored_servers.get(name) or {}
        drifts.append(
            Drift(
                "server_removed",
                name,
                Severity.LOW,
                f"server is no longer present in the configuration (was {record.get('toolCount', 0)} tools)",
            )
        )
    for name in sorted(current_names - stored_names):
        record = current_records[name]
        drifts.append(
            Drift(
                "server_added",
                name,
                Severity.MEDIUM,
                f"new server with {record['toolCount']} tool(s) and {record['source']['label'] if record.get('source') else 'no package'} is not covered by the lockfile",
            )
        )

    for name in sorted(stored_names & current_names):
        stored = stored_servers[name]
        current = current_records[name]
        stored_tools = stored.get("tools") or {}
        current_tools = current.get("tools") or {}
        tool_drift = False

        for tool_name in sorted(set(stored_tools) - set(current_tools)):
            tool_drift = True
            drifts.append(
                Drift("tool_removed", name, Severity.MEDIUM, "tool is missing from the current definition", tool_name)
            )
        for tool_name in sorted(set(current_tools) - set(stored_tools)):
            tool_drift = True
            drifts.append(
                Drift("tool_added", name, Severity.MEDIUM, "new tool is not covered by the lockfile", tool_name)
            )
        for tool_name in sorted(set(stored_tools) & set(current_tools)):
            before, after = stored_tools[tool_name], current_tools[tool_name]
            if before.get("hash") == after.get("hash"):
                continue
            tool_drift = True
            parts = []
            if before.get("descriptionHash") != after.get("descriptionHash"):
                parts.append("description")
            if before.get("schemaHash") != after.get("schemaHash"):
                parts.append("input schema")
            if not parts:
                parts.append("annotations or tool metadata")
            drifts.append(
                Drift(
                    "tool_modified",
                    name,
                    Severity.HIGH,
                    "tool fingerprint changed: " + ", ".join(parts),
                    tool_name,
                )
            )

        changes = _server_field_changes(stored, current)
        if stored.get("serverHash") != current.get("serverHash") and not changes and not tool_drift:
            changes.append("server fingerprint")
        if changes:
            drifts.append(
                Drift(
                    "server_modified",
                    name,
                    Severity.HIGH,
                    "server configuration changed: " + ", ".join(changes),
                )
            )

    severity_order = {severity: severity.rank for severity in Severity}
    drifts.sort(key=lambda item: (-severity_order[item.severity], item.server, item.kind, item.tool))
    return drifts


def lockfile_targets(servers: list[ServerSpec]) -> list[str]:
    return sorted({display_path(server.source_file) for server in servers})
