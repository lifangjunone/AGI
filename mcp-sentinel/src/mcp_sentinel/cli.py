"""Command line interface for MCP Sentinel."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Sequence

from . import __version__
from .config import ConfigError, load_configs
from .db import DEFAULT_DB, HistoryStore
from .lockfile import (
    DEFAULT_LOCKFILE,
    Drift,
    LockfileError,
    build_lockfile,
    read_lockfile,
    verify_lockfile,
    write_lockfile,
)
from .models import SEVERITY_ORDER, ScanResult, Severity
from .probe import ProbeError, probe_manifest, probe_server
from .rules import redact_text, rule_catalog
from .sarif import to_sarif
from .scanner import scan

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_GATE = 2

SEVERITY_COLORS = {
    "critical": "\033[1;91m",
    "high": "\033[31m",
    "medium": "\033[33m",
    "low": "\033[36m",
    "info": "\033[34m",
}
RESET = "\033[0m"


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # pragma: no cover - argparse plumbing
        self.print_usage(sys.stderr)
        self.exit(EXIT_ERROR, f"{self.prog}: error: {message}\n")


def _color_enabled(no_color: bool) -> bool:
    if no_color or os.environ.get("NO_COLOR"):
        return False
    return sys.stdout.isatty()


def _paint(text: str, severity: str | None, enabled: bool) -> str:
    if not enabled or severity not in SEVERITY_COLORS:
        return text
    return f"{SEVERITY_COLORS[severity]}{text}{RESET}"


def _truncate(value: Any, width: int) -> str:
    text = "" if value is None else str(value)
    text = " ".join(text.split())
    if width <= 1:
        return text[:width]
    return text if len(text) <= width else text[: width - 1] + "…"


def _render_table(
    headers: list[str],
    rows: list[list[str]],
    *,
    widths: list[int],
    color: bool = False,
    severity_column: int | None = None,
    severities: list[str] | None = None,
) -> str:
    cells = [[_truncate(cell, widths[index]) for index, cell in enumerate(row)] for row in rows]
    table_rows = [headers] + cells
    computed = [
        min(widths[index], max(len(str(row[index])) for row in table_rows)) for index in range(len(headers))
    ]
    lines = []
    header_line = "  ".join(str(headers[index]).upper().ljust(computed[index]) for index in range(len(headers)))
    lines.append(header_line.rstrip())
    lines.append("  ".join("-" * computed[index] for index in range(len(headers))))
    for row_index, row in enumerate(cells):
        painted = []
        for index, cell in enumerate(row):
            padded = cell.ljust(computed[index])
            if color and severity_column == index and severities:
                padded = _paint(padded, severities[row_index], True)
            painted.append(padded)
        lines.append("  ".join(painted).rstrip())
    return "\n".join(lines)


def _counts_line(counts: dict[str, int], color: bool) -> str:
    parts = []
    for severity in SEVERITY_ORDER:
        label = f"{severity.value.upper()} {counts.get(severity.value, 0)}"
        parts.append(_paint(label, severity.value, color))
    parts.append(f"TOTAL {counts.get('total', 0)}")
    return "  ".join(parts)


def _scan_header(result: ScanResult, color: bool) -> str:
    bold = "\033[1m" if color else ""
    reset = RESET if color else ""
    lines = [
        f"{bold}MCP Sentinel {__version__} — scan{reset}",
        f"Targets : {', '.join(result.targets)}",
        f"Files   : {len(result.files)} | Servers: {len(result.servers)} | Tools: {sum(len(server.tools) for server in result.servers)} | {result.duration_ms} ms",
        f"Findings: {_counts_line(result.counts(), color)}",
    ]
    return "\n".join(lines)


def _scan_table(result: ScanResult, color: bool) -> str:
    rows: list[list[str]] = []
    severities: list[str] = []
    for finding in result.findings:
        location = f"{Path(finding.file).name}:{finding.line}" if finding.line else (Path(finding.file).name if finding.file else "")
        rows.append(
            [
                finding.severity.value.upper(),
                finding.rule_id,
                finding.server or "-",
                finding.tool or "-",
                location or "-",
                finding.message,
            ]
        )
        severities.append(finding.severity.value)
    if not rows:
        return "No findings. MCP servers match the current rule baseline."
    terminal_width = shutil.get_terminal_size((160, 20)).columns
    message_width = max(50, min(110, terminal_width - 88))
    return _render_table(
        ["Severity", "Rule", "Server", "Tool", "Location", "Message"],
        rows,
        widths=[9, 7, 22, 20, 32, message_width],
        color=color,
        severity_column=0,
        severities=severities,
    )


def _write_output(path: str, content: str) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(content, encoding="utf-8")
    return destination


def _store_result(
    result: ScanResult,
    *,
    exit_code: int,
    command: str,
    db_path: str | None,
) -> int | None:
    if db_path == "none":
        return None
    try:
        store = HistoryStore(db_path or DEFAULT_DB)
        return store.record(result, exit_code=exit_code, command=command)
    except Exception as exc:  # sqlite failures must not break a CI scan
        print(f"warning: could not write scan history: {exc}", file=sys.stderr)
        return None


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def cmd_scan(args: argparse.Namespace, argv: Sequence[str]) -> int:
    result = scan(args.paths, probe=args.probe, probe_timeout=args.probe_timeout)
    threshold = None if args.fail_on == "none" else Severity.coerce(args.fail_on)
    failed = result.gate_failed(threshold)
    exit_code = EXIT_GATE if failed else EXIT_OK
    command = "mcp-sentinel " + " ".join(argv)
    scan_id = _store_result(result, exit_code=exit_code, command=command, db_path=args.db)
    color = _color_enabled(args.no_color)

    if args.format == "json":
        payload = result.to_dict()
        payload["gate"] = {
            "fail_on": args.fail_on,
            "failed": failed,
            "exit_code": exit_code,
        }
        payload["scan_id"] = scan_id
        rendered = json.dumps(payload, indent=2, ensure_ascii=False)
    elif args.format == "sarif":
        rendered = json.dumps(to_sarif(result), indent=2, ensure_ascii=False)
    else:
        chunks = []
        if not args.quiet:
            chunks.append(_scan_header(result, color))
        chunks.append(_scan_table(result, color))
        if not args.quiet:
            if threshold is None:
                gate = "Gate: disabled (--fail-on none)"
            elif failed:
                count = sum(1 for finding in result.findings if finding.severity.rank >= threshold.rank)
                gate = _paint(f"Gate: fail-on={threshold.value} → FAIL ({count} finding(s) at or above threshold)", "critical", color)
            else:
                gate = f"Gate: fail-on={threshold.value} → PASS"
            chunks.append(gate)
            if scan_id is not None:
                chunks.append(f"History: scan #{scan_id} stored in {args.db or DEFAULT_DB}")
        rendered = "\n\n".join(chunks)

    if args.output:
        destination = _write_output(args.output, rendered + "\n")
        if not args.quiet:
            print(f"Wrote {args.format} report to {destination}", file=sys.stderr)
    elif not args.quiet or args.format != "table":
        print(rendered)

    errors = result.errors
    for error in errors:
        print(f"probe warning: {redact_text(error)}", file=sys.stderr)
    return exit_code


def cmd_lock(args: argparse.Namespace) -> int:
    documents, digest = load_configs(args.paths)
    servers = [server for document in documents for server in document.servers]
    document = build_lockfile(servers, digest, args.paths or ["."])
    destination = write_lockfile(document, args.lockfile)
    if args.json:
        print(
            json.dumps(
                {
                    "lockfile": str(destination),
                    "servers": document["serverCount"],
                    "tools": document["toolCount"],
                    "config_digest": digest,
                },
                indent=2,
            )
        )
    elif not args.quiet:
        print(f"Lockfile written: {destination}")
        print(f"Servers: {document['serverCount']} | Tools: {document['toolCount']} | Files: {len(documents)}")
        print(f"Config digest: {digest}")
        print("Next: commit the lockfile, then run `mcp-sentinel verify` in CI.")
    return EXIT_OK


def _drift_table(drifts: list[Drift], color: bool) -> str:
    rows = [
        [drift.severity.value.upper(), drift.kind, drift.server or "-", drift.tool or "-", drift.detail]
        for drift in drifts
    ]
    terminal_width = shutil.get_terminal_size((150, 20)).columns
    return _render_table(
        ["Severity", "Kind", "Server", "Tool", "Detail"],
        rows,
        widths=[9, 30, 22, 20, max(40, min(90, terminal_width - 95))],
        color=color,
        severity_column=0,
        severities=[drift.severity.value for drift in drifts],
    )


def cmd_verify(args: argparse.Namespace) -> int:
    color = _color_enabled(args.no_color)
    documents, _digest = load_configs(args.paths)
    servers = [server for document in documents for server in document.servers]
    lock_data = read_lockfile(args.lockfile)
    drifts = verify_lockfile(servers, lock_data)
    ok = not drifts
    exit_code = EXIT_OK if ok else EXIT_GATE

    if args.format == "json":
        payload = {
            "lockfile": args.lockfile,
            "ok": ok,
            "servers": len(servers),
            "tools": sum(len(server.tools) for server in servers),
            "drift": [drift.to_dict() for drift in drifts],
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return exit_code

    print(f"Lockfile : {args.lockfile}")
    print(f"Servers  : {len(servers)} | Tools: {sum(len(server.tools) for server in servers)}")
    if ok:
        print(_paint("Result   : CLEAN — configuration matches the lockfile", "low", color))
        return EXIT_OK
    print(_paint(f"Result   : DRIFT DETECTED — {len(drifts)} difference(s)", "critical", color))
    print()
    print(_drift_table(drifts, color))
    print()
    print("Run `mcp-sentinel lock` after reviewing the change, or revert the modified configuration.")
    return exit_code


def cmd_probe(args: argparse.Namespace) -> int:
    documents, _digest = load_configs(args.paths)
    servers = [server for document in documents for server in document.servers]
    if args.server:
        wanted = {name.strip() for name in args.server}
        servers = [server for server in servers if server.name in wanted]
    if not servers:
        raise ConfigError("no matching servers to probe")
    stdio_servers = [server for server in servers if server.is_stdio and server.command]
    if not stdio_servers:
        raise ConfigError("no stdio servers with a command were found; only stdio servers can be probed")

    outcomes = {}
    failures = 0
    summary: list[str] = []
    for server in stdio_servers:
        try:
            outcome = probe_server(server, timeout=args.timeout)
        except ProbeError as exc:
            failures += 1
            summary.append(f'error: server "{server.name}" probe failed: {redact_text(str(exc))}')
            continue
        outcomes[server.name] = outcome
        info = outcome.server_info.get("name") or server.name
        version = outcome.server_info.get("version") or "?"
        summary.append(
            f'Probed {server.name}: {len(outcome.tools)} tool(s), protocol {outcome.protocol_version or "?"}, '
            f'server {info} {version}'
        )
        for tool in outcome.tools:
            summary.append(f"  - {tool.name}")

    if not outcomes:
        for line in summary:
            print(line, file=sys.stderr)
        return EXIT_ERROR
    for line in summary:
        print(line, file=sys.stderr if not args.output else sys.stdout)

    manifest = probe_manifest(servers, outcomes, include_env=args.include_env)
    rendered = json.dumps(manifest, indent=2, ensure_ascii=False)
    if args.output:
        destination = _write_output(args.output, rendered + "\n")
        print(f"Wrote probe manifest: {destination}")
    else:
        print(rendered)
    return EXIT_OK if failures == 0 else EXIT_ERROR


def cmd_history(args: argparse.Namespace) -> int:
    store = HistoryStore(args.db or DEFAULT_DB)
    scans = store.list_scans(limit=args.limit)
    if args.json:
        print(json.dumps(scans, indent=2, ensure_ascii=False))
        return EXIT_OK
    if not scans:
        print(f"No scan history yet in {args.db or DEFAULT_DB}.")
        return EXIT_OK
    color = _color_enabled(args.no_color)
    rows = []
    severities = []
    for item in scans:
        counts = item.get("counts") or {}
        rows.append(
            [
                str(item["id"]),
                item["created_at"],
                ", ".join(item["targets"]),
                str(item["total"]),
                str(counts.get("critical", 0)),
                str(counts.get("high", 0)),
                str(item["exit_code"]),
            ]
        )
        severities.append(item.get("max_severity") or "info")
    print(f"Scan history ({args.db or DEFAULT_DB}):")
    print(
        _render_table(
            ["ID", "Created", "Targets", "Total", "Crit", "High", "Exit"],
            rows,
            widths=[5, 26, 46, 6, 5, 5, 5],
            color=color,
            severity_column=0,
            severities=severities,
        )
    )
    return EXIT_OK


def cmd_rules(args: argparse.Namespace) -> int:
    catalog = rule_catalog()
    if args.format == "json":
        payload = [
            {
                "id": rule.id,
                "title": rule.title,
                "severity": rule.severity.value,
                "category": rule.category,
                "description": rule.description,
                "remediation": rule.remediation,
                "tags": list(rule.tags),
            }
            for rule in catalog
        ]
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return EXIT_OK
    color = _color_enabled(args.no_color)
    rows = [[rule.id, rule.severity.value.upper(), rule.category, rule.title] for rule in catalog]
    print(f"MCP Sentinel rule catalog ({len(catalog)} rules):")
    print(
        _render_table(
            ["Rule", "Severity", "Category", "Title"],
            rows,
            widths=[7, 9, 18, 80],
            color=color,
            severity_column=1,
            severities=[rule.severity.value for rule in catalog],
        )
    )
    return EXIT_OK


def cmd_serve(args: argparse.Namespace) -> int:
    from .web import serve as web_serve

    store = HistoryStore(args.db or DEFAULT_DB)
    try:
        httpd, url = web_serve(store, host=args.host, port=args.port)
    except OSError as exc:
        print(f"error: cannot bind dashboard on {args.host}:{args.port}: {exc}", file=sys.stderr)
        return EXIT_ERROR
    print(f"MCP Sentinel dashboard: {url}")
    print(f"History database: {args.db or DEFAULT_DB}")
    print("Press Ctrl+C to stop.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping dashboard.")
    finally:
        httpd.server_close()
    return EXIT_OK


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--no-color", action="store_true", help="disable ANSI colors")


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(
        prog="mcp-sentinel",
        description="Audit MCP server configurations, lock tool fingerprints and gate CI.",
    )
    parser.add_argument("--version", action="version", version=f"mcp-sentinel {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    scan_parser = subparsers.add_parser("scan", help="scan MCP configs and grade findings")
    scan_parser.add_argument("paths", nargs="*", help="config files or directories (default: current directory)")
    scan_parser.add_argument("--format", choices=("table", "json", "sarif"), default="table")
    scan_parser.add_argument("--output", help="write the report to this file")
    scan_parser.add_argument(
        "--fail-on",
        choices=("critical", "high", "medium", "low", "info", "none"),
        default="high",
        help="minimum severity that fails the gate (default: high)",
    )
    scan_parser.add_argument("--probe", action="store_true", help="probe local stdio servers for tools/list")
    scan_parser.add_argument("--probe-timeout", type=float, default=8.0, help="per-server probe timeout in seconds")
    scan_parser.add_argument("--db", help=f"SQLite history path (default: {DEFAULT_DB}); use 'none' to disable")
    scan_parser.add_argument("--quiet", action="store_true", help="suppress the summary (SARIF/JSON unaffected)")
    _add_common(scan_parser)
    scan_parser.set_defaults(func=cmd_scan)

    lock_parser = subparsers.add_parser("lock", help="write the MCP server/tool lockfile")
    lock_parser.add_argument("paths", nargs="*", help="config files or directories (default: current directory)")
    lock_parser.add_argument("--lockfile", default=DEFAULT_LOCKFILE, help=f"output path (default: {DEFAULT_LOCKFILE})")
    lock_parser.add_argument("--json", action="store_true", help="print a machine-readable summary")
    lock_parser.add_argument("--quiet", action="store_true")
    _add_common(lock_parser)
    lock_parser.set_defaults(func=cmd_lock)

    verify_parser = subparsers.add_parser("verify", help="verify configs against the lockfile")
    verify_parser.add_argument("paths", nargs="*", help="config files or directories (default: current directory)")
    verify_parser.add_argument("--lockfile", default=DEFAULT_LOCKFILE, help=f"lockfile path (default: {DEFAULT_LOCKFILE})")
    verify_parser.add_argument("--format", choices=("table", "json"), default="table")
    _add_common(verify_parser)
    verify_parser.set_defaults(func=cmd_verify)

    probe_parser = subparsers.add_parser("probe", help="live-probe stdio servers and write a tool manifest")
    probe_parser.add_argument("paths", nargs="*", help="config files or directories")
    probe_parser.add_argument("--server", action="append", help="only probe this server (repeatable)")
    probe_parser.add_argument("--timeout", type=float, default=8.0, help="per-server timeout in seconds")
    probe_parser.add_argument("--output", help="write the probed manifest JSON here")
    probe_parser.add_argument("--include-env", action="store_true", help="include raw env values in the manifest")
    _add_common(probe_parser)
    probe_parser.set_defaults(func=cmd_probe)

    history_parser = subparsers.add_parser("history", help="show recent scans from SQLite")
    history_parser.add_argument("--db", help=f"SQLite history path (default: {DEFAULT_DB})")
    history_parser.add_argument("--limit", type=int, default=20)
    history_parser.add_argument("--json", action="store_true")
    _add_common(history_parser)
    history_parser.set_defaults(func=cmd_history)

    serve_parser = subparsers.add_parser("serve", help="serve the read-only findings dashboard")
    serve_parser.add_argument("--db", help=f"SQLite history path (default: {DEFAULT_DB})")
    serve_parser.add_argument("--host", default="0.0.0.0")
    serve_parser.add_argument("--port", type=int, default=8765)
    _add_common(serve_parser)
    serve_parser.set_defaults(func=cmd_serve)

    rules_parser = subparsers.add_parser("rules", help="list the built-in rule catalog")
    rules_parser.add_argument("--format", choices=("table", "json"), default="table")
    _add_common(rules_parser)
    rules_parser.set_defaults(func=cmd_rules)

    version_parser = subparsers.add_parser("version", help="print the version")
    version_parser.set_defaults(func=lambda _args: (print(f"mcp-sentinel {__version__}"), EXIT_OK)[1])
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(argv) if argv is not None else sys.argv[1:]
    parser = build_parser()
    args = parser.parse_args(arguments)
    try:
        if args.command == "scan":
            return cmd_scan(args, arguments)
        return int(args.func(args))
    except (ConfigError, LockfileError, ProbeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
