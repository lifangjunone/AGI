"""Scan orchestration: load configs, optionally probe, run rules."""

from __future__ import annotations

import time
from datetime import datetime, timezone

from .config import display_path, load_configs
from .models import ScanResult
from .probe import ProbeError, probe_server
from .rules import analyze


def scan(
    paths: list[str] | None = None,
    *,
    probe: bool = False,
    probe_timeout: float = 8.0,
) -> ScanResult:
    started = time.monotonic()
    started_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    documents, digest = load_configs(paths)
    servers = [server for document in documents for server in document.servers]
    files = [display_path(document.path) for document in documents]
    targets = paths or ["."]

    probe_errors: list[str] = []
    if probe:
        for server in servers:
            if not server.is_stdio or not server.command:
                continue
            try:
                outcome = probe_server(server, timeout=probe_timeout)
            except ProbeError as exc:
                probe_errors.append(f'Server "{server.name}" live probe failed: {exc}')
                continue
            server.probed = True
            if outcome.tools:
                server.tools = outcome.tools

    findings = analyze(servers, probe_errors)
    duration_ms = int((time.monotonic() - started) * 1000)
    return ScanResult(
        findings=findings,
        servers=servers,
        files=files,
        config_digest=digest,
        started_at=started_at,
        duration_ms=duration_ms,
        targets=list(targets),
        errors=probe_errors,
    )
