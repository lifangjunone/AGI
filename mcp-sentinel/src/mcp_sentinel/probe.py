"""Minimal stdio MCP probe: initialize handshake + tools/list, fully offline."""

from __future__ import annotations

import json
import os
import queue
import shutil
import signal
import subprocess
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import __version__
from .models import ServerSpec, ToolSpec

SAFE_ENV_KEYS = {
    "PATH",
    "HOME",
    "LANG",
    "LC_ALL",
    "LC_CTYPE",
    "TMPDIR",
    "TEMP",
    "TMP",
    "USER",
    "LOGNAME",
    "SHELL",
    "PWD",
    "PYTHONPATH",
    "VIRTUAL_ENV",
    "NODE_PATH",
    "SYSTEMROOT",
    "COMSPEC",
    "PATHEXT",
}


class ProbeError(Exception):
    """Raised when a stdio server cannot complete the MCP handshake."""


@dataclass
class ProbeOutcome:
    tools: list[ToolSpec] = field(default_factory=list)
    server_info: dict[str, Any] = field(default_factory=dict)
    protocol_version: str = ""
    logs: list[str] = field(default_factory=list)
    stderr: str = ""


class _StdioClient:
    def __init__(self, server: ServerSpec, timeout: float) -> None:
        self.server = server
        self.timeout = timeout
        self.deadline = time.monotonic() + timeout
        self.process: subprocess.Popen[str] | None = None
        self.queue: queue.Queue[str | None] = queue.Queue()
        self.logs: list[str] = []
        self.stderr_lines: list[str] = []
        self.threads: list[threading.Thread] = []

    def _env(self) -> dict[str, str]:
        env = {key: value for key, value in os.environ.items() if key in SAFE_ENV_KEYS}
        env.update(self.server.env)
        return env

    def _spawn(self) -> None:
        command = self.server.command
        if not command:
            raise ProbeError("server has no command; only stdio servers can be probed")
        executable = command if os.path.sep in command else shutil.which(command)
        if not executable:
            raise ProbeError(f"executable not found on PATH: {command}")
        cwd = self.server.cwd
        if cwd and not Path(cwd).is_dir():
            cwd = None
        try:
            self.process = subprocess.Popen(
                [executable, *self.server.args],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                cwd=cwd,
                env=self._env(),
                start_new_session=True,
            )
        except OSError as exc:
            raise ProbeError(f"failed to start {command}: {exc}") from exc

        stdout_thread = threading.Thread(target=self._read_stdout, daemon=True)
        stderr_thread = threading.Thread(target=self._read_stderr, daemon=True)
        self.threads = [stdout_thread, stderr_thread]
        stdout_thread.start()
        stderr_thread.start()

    def _read_stdout(self) -> None:
        assert self.process and self.process.stdout
        try:
            for line in self.process.stdout:
                self.queue.put(line)
        except (ValueError, OSError):
            pass
        finally:
            self.queue.put(None)

    def _read_stderr(self) -> None:
        assert self.process and self.process.stderr
        try:
            for line in self.process.stderr:
                self.stderr_lines.append(line.rstrip())
                if len(self.stderr_lines) > 60:
                    del self.stderr_lines[0]
        except (ValueError, OSError):
            pass

    def _send(self, payload: dict[str, Any]) -> None:
        assert self.process and self.process.stdin
        try:
            self.process.stdin.write(json.dumps(payload, separators=(",", ":")) + "\n")
            self.process.stdin.flush()
        except (BrokenPipeError, OSError) as exc:
            raise ProbeError(f"server closed stdin: {exc}") from exc

    def _remaining(self) -> float:
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise ProbeError(f"timed out after {self.timeout:g}s waiting for the server handshake")
        return remaining

    def _read_response(self, request_id: int) -> dict[str, Any]:
        while True:
            try:
                line = self.queue.get(timeout=self._remaining())
            except queue.Empty as exc:
                raise ProbeError(f"timed out after {self.timeout:g}s waiting for response id={request_id}") from exc
            if line is None:
                stderr = " | ".join(self.stderr_lines[-3:])
                raise ProbeError(f"server exited before responding (stderr: {stderr or 'empty'})")
            text = line.strip()
            if not text:
                continue
            try:
                message = json.loads(text)
            except json.JSONDecodeError:
                self.logs.append(text[:200])
                continue
            if not isinstance(message, dict):
                continue
            if message.get("id") == request_id:
                if "error" in message:
                    error = message["error"]
                    raise ProbeError(f"JSON-RPC error: {error}")
                return message
            if "method" in message and "id" in message:
                # Server-to-client request we do not implement; answer politely.
                self._send(
                    {
                        "jsonrpc": "2.0",
                        "id": message["id"],
                        "error": {"code": -32601, "message": "method not supported by mcp-sentinel probe"},
                    }
                )
            else:
                self.logs.append(text[:200])

    def handshake(self) -> ProbeOutcome:
        self._spawn()
        try:
            self._send(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "clientInfo": {"name": "mcp-sentinel", "version": __version__},
                    },
                }
            )
            init = self._read_response(1)
            result = init.get("result") or {}
            self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})
            self._send({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
            tools_response = self._read_response(2)
            raw_tools = (tools_response.get("result") or {}).get("tools") or []
            tools = [
                ToolSpec.from_raw(
                    item,
                    server=self.server.name,
                    source_file=self.server.source_file,
                    line=0,
                )
                for item in raw_tools
                if isinstance(item, dict)
            ]
            return ProbeOutcome(
                tools=tools,
                server_info=result.get("serverInfo") if isinstance(result.get("serverInfo"), dict) else {},
                protocol_version=str(result.get("protocolVersion") or ""),
                logs=self.logs,
                stderr="\n".join(self.stderr_lines[-20:]),
            )
        finally:
            self.close()

    def close(self) -> None:
        process = self.process
        if process is None:
            return
        try:
            if process.stdin:
                process.stdin.close()
        except OSError:
            pass
        if process.poll() is None:
            try:
                os.killpg(os.getpgid(process.pid), signal.SIGTERM)
            except (ProcessLookupError, PermissionError, AttributeError):
                process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(os.getpgid(process.pid), signal.SIGKILL)
                except (ProcessLookupError, PermissionError, AttributeError):
                    process.kill()
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    pass
        for thread in self.threads:
            thread.join(timeout=1)
        for stream in (process.stdout, process.stderr):
            try:
                if stream:
                    stream.close()
            except OSError:
                pass


def probe_server(server: ServerSpec, timeout: float = 8.0) -> ProbeOutcome:
    if not server.is_stdio:
        raise ProbeError(f"server transport is {server.transport}; only stdio can be probed")
    client = _StdioClient(server, timeout)
    return client.handshake()


def probe_manifest(servers: list[ServerSpec], outcomes: dict[str, ProbeOutcome], *, include_env: bool = False) -> dict[str, Any]:
    entries: dict[str, Any] = {}
    for server in servers:
        if not server.is_stdio:
            continue
        outcome = outcomes.get(server.name)
        entry: dict[str, Any] = {
            "command": server.command,
            "args": server.args,
            "tools": [tool.to_dict() for tool in (outcome.tools if outcome else server.tools)],
            "probe": {
                "protocolVersion": outcome.protocol_version if outcome else "",
                "serverInfo": outcome.server_info if outcome else {},
                "tools": len(outcome.tools) if outcome else 0,
            },
        }
        if server.cwd:
            entry["cwd"] = server.cwd
        if include_env:
            entry["env"] = server.env
        entries[server.name] = entry
    return {"mcpServers": entries}
