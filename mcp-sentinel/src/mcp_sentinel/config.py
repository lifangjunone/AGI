"""Discovery and parsing of MCP client configuration files.

Supported shapes
----------------
* Claude Desktop / Cursor:      ``{"mcpServers": {...}}``
* VS Code:                      ``{"servers": {...}}`` or ``{"mcp": {"servers": {...}}}``
* Zed:                          ``{"context_servers": {...}}``
* Single-server manifest:       ``{"name": "...", "command": "...", "tools": [...]}``
* Server inventories with tools: a ``tools`` array on any server entry.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from .models import ServerSpec, ToolSpec, sha256_obj

DISCOVERY_NAMES = {
    "mcp.json",
    ".mcp.json",
    "mcp-sentinel.json",
    "claude_desktop_config.json",
    "mcp_servers.json",
}
PRUNE_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "dist",
    "build",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "site-packages",
}


class ConfigError(Exception):
    """Raised when a configuration path cannot be read or parsed."""


@dataclass
class ConfigDocument:
    path: str
    servers: list[ServerSpec] = field(default_factory=list)
    raw_text: str = ""


def _server_container(data: dict[str, Any]) -> tuple[dict[str, Any], str] | None:
    candidates: list[tuple[Any, str]] = [
        (data.get("mcpServers"), "mcpServers"),
        (data.get("servers"), "servers"),
        (data.get("context_servers"), "context_servers"),
        ((data.get("mcp") or {}).get("servers") if isinstance(data.get("mcp"), dict) else None, "mcp.servers"),
    ]
    for value, label in candidates:
        if isinstance(value, dict):
            return {str(key): item for key, item in value.items() if isinstance(item, dict)}, label
        if isinstance(value, list):
            mapped: dict[str, Any] = {}
            for index, item in enumerate(value):
                if isinstance(item, dict):
                    mapped[str(item.get("name") or f"server-{index + 1}")] = item
            if mapped:
                return mapped, label + "[list]"
    return None


def _is_single_server(data: dict[str, Any]) -> bool:
    return any(key in data for key in ("command", "url", "tools")) and not isinstance(data.get("servers"), dict)


def _as_string_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, (list, tuple)):
        return [str(item) for item in value]
    return [str(value)]


def _as_env(value: Any) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    env: dict[str, str] = {}
    for key, item in value.items():
        if item is None:
            env[str(key)] = ""
        elif isinstance(item, (dict, list)):
            env[str(key)] = json.dumps(item, ensure_ascii=False, sort_keys=True)
        else:
            env[str(key)] = str(item)
    return env


def _transport(raw: dict[str, Any], has_url: bool) -> str:
    declared = str(raw.get("type") or raw.get("transport") or "").strip().lower()
    aliases = {
        "streamable-http": "http",
        "streamable_http": "http",
        "http": "http",
        "sse": "sse",
        "stdio": "stdio",
    }
    if declared in aliases:
        return aliases[declared]
    return "http" if has_url else "stdio"


class _Locator:
    """Best-effort source line lookup for JSON keys (no extra dependencies)."""

    def __init__(self, text: str) -> None:
        self.text = text

    def find(self, name: str, start: int = 0) -> tuple[int, int]:
        if not name:
            return 0, start
        needle = json.dumps(name, ensure_ascii=False)
        index = self.text.find(needle, start)
        if index < 0:
            index = self.text.find(name, start)
        if index < 0:
            return 0, start
        line = self.text.count("\n", 0, index) + 1
        return line, index + len(needle)


def _parse_server(
    name: str,
    raw: dict[str, Any],
    *,
    path: str,
    line: int,
    cursor: int,
    locator: _Locator,
) -> tuple[ServerSpec, int]:
    command_raw = raw.get("command")
    command: str | None
    args = _as_string_list(raw.get("args"))
    if isinstance(command_raw, list) and command_raw:
        command = str(command_raw[0])
        args = [str(item) for item in command_raw[1:]] + args
    elif command_raw is not None:
        command = str(command_raw)
    else:
        command = None

    url = raw.get("url") or raw.get("serverUrl") or raw.get("endpoint")
    env = _as_env(raw.get("env"))
    headers = _as_env(raw.get("headers"))
    transport = _transport(raw, bool(url))

    tools: list[ToolSpec] = []
    tool_cursor = cursor
    tools_raw = raw.get("tools")
    if isinstance(tools_raw, list):
        for tool_raw in tools_raw:
            if not isinstance(tool_raw, dict):
                continue
            tool_name = str(tool_raw.get("name", "<unnamed>"))
            tool_line, tool_cursor = locator.find(tool_name, tool_cursor)
            tools.append(
                ToolSpec.from_raw(
                    tool_raw,
                    server=name,
                    source_file=path,
                    line=tool_line,
                )
            )

    metadata: dict[str, Any] = {}
    for key in ("publisher", "version", "source", "registry", "disabled", "description"):
        if key in raw:
            metadata[key] = raw[key]
    if raw.get("disabled") is True:
        metadata["disabled"] = True

    server = ServerSpec(
        name=name,
        source_file=path,
        transport=transport,
        command=command,
        args=args,
        env=env,
        cwd=str(raw["cwd"]) if raw.get("cwd") else None,
        url=str(url) if url else None,
        headers=headers,
        instructions=str(raw.get("instructions") or ""),
        tools=tools,
        line=line,
        probed=False,
        metadata=metadata,
    )
    return server, tool_cursor


def parse_document(path: str, text: str) -> ConfigDocument:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ConfigError(f"{path}: invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: expected a JSON object at the top level")

    locator = _Locator(text)
    servers: list[ServerSpec] = []
    container = _server_container(data)
    if container is not None:
        entries, _label = container
        cursor = 0
        for raw_name, raw in entries.items():
            line, cursor = locator.find(raw_name, cursor)
            server, _ = _parse_server(
                raw_name,
                raw,
                path=path,
                line=line,
                cursor=cursor,
                locator=locator,
            )
            servers.append(server)
    elif _is_single_server(data):
        name = str(data.get("name") or Path(path).stem)
        line, cursor = locator.find(name, 0)
        server, _ = _parse_server(
            name,
            data,
            path=path,
            line=line or 1,
            cursor=cursor,
            locator=locator,
        )
        servers.append(server)

    return ConfigDocument(path=path, servers=servers, raw_text=text)


def _discover(directory: Path, max_depth: int = 8) -> list[Path]:
    found: list[Path] = []
    root_depth = len(directory.parts)
    for current, dirs, files in os.walk(directory):
        depth = len(Path(current).parts) - root_depth
        dirs[:] = sorted(d for d in dirs if d not in PRUNE_DIRS and not d.startswith(".git"))
        if depth >= max_depth:
            dirs[:] = []
        for filename in sorted(files):
            lowered = filename.lower()
            if lowered in DISCOVERY_NAMES or lowered.endswith(".mcp.json"):
                found.append(Path(current) / filename)
    return found


def resolve_paths(paths: Iterable[str] | None) -> list[Path]:
    requested = [Path(item).expanduser() for item in (paths or [])]
    if not requested:
        requested = [Path.cwd()]

    resolved: list[Path] = []
    seen: set[Path] = set()
    missing: list[str] = []
    for item in requested:
        if not item.exists():
            missing.append(str(item))
            continue
        candidates = [item] if item.is_file() else _discover(item)
        for candidate in candidates:
            absolute = candidate.resolve()
            if absolute not in seen:
                seen.add(absolute)
                resolved.append(absolute)

    if missing:
        raise ConfigError("path not found: " + ", ".join(missing))
    if not resolved:
        raise ConfigError(
            "no MCP configuration found. Pass a file or directory explicitly "
            f"(looked for {', '.join(sorted(DISCOVERY_NAMES))})"
        )
    return sorted(resolved)


def load_configs(paths: Iterable[str] | None = None) -> tuple[list[ConfigDocument], str]:
    files = resolve_paths(paths)
    documents: list[ConfigDocument] = []
    seen_names: dict[str, int] = {}
    digest_entries: list[dict[str, str]] = []

    for path in files:
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise ConfigError(f"{path}: cannot read file: {exc}") from exc
        document = parse_document(str(path), text)
        if not document.servers:
            continue
        try:
            display = str(path.relative_to(Path.cwd()))
        except ValueError:
            display = str(path)
        digest_entries.append({"path": display, "sha256": sha256_obj(text)})
        for server in document.servers:
            count = seen_names.get(server.name, 0)
            seen_names[server.name] = count + 1
            if count:
                original = server.name
                server.metadata["duplicate_of"] = original
                server.name = f"{original}#{count + 1}"
        documents.append(document)

    if not documents:
        raise ConfigError(
            "no MCP server definitions found in "
            + ", ".join(str(path) for path in files)
            + " (expected mcpServers / servers / context_servers, or a single-server manifest)"
        )

    return documents, sha256_obj(sorted(digest_entries, key=lambda entry: entry["path"]))


def display_path(path: str) -> str:
    try:
        return str(Path(path).resolve().relative_to(Path.cwd()))
    except ValueError:
        return path
