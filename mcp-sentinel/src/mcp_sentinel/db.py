"""SQLite scan history used by the CLI and the read-only dashboard."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .models import ScanResult
from .sarif import to_sarif

DEFAULT_DB = Path(".mcp-sentinel") / "history.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    command TEXT,
    targets TEXT,
    files TEXT,
    config_digest TEXT,
    exit_code INTEGER,
    total INTEGER NOT NULL DEFAULT 0,
    counts TEXT NOT NULL,
    max_severity TEXT,
    duration_ms INTEGER,
    result_json TEXT NOT NULL,
    sarif_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS findings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id INTEGER NOT NULL,
    rule_id TEXT NOT NULL,
    severity TEXT NOT NULL,
    category TEXT,
    server TEXT,
    tool TEXT,
    file TEXT,
    line INTEGER,
    title TEXT,
    message TEXT,
    evidence TEXT,
    remediation TEXT,
    fingerprint TEXT,
    FOREIGN KEY (scan_id) REFERENCES scans(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_findings_scan ON findings(scan_id);
CREATE INDEX IF NOT EXISTS idx_findings_severity ON findings(severity);
"""


class HistoryStore:
    def __init__(self, path: str | Path = DEFAULT_DB) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as connection:
            connection.executescript(SCHEMA)
            connection.commit()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def record(self, result: ScanResult, *, exit_code: int, command: str) -> int:
        counts = result.counts()
        max_severity = result.max_severity()
        result_json = json.dumps(result.to_dict(), ensure_ascii=False)
        sarif_json = json.dumps(to_sarif(result), ensure_ascii=False)
        with closing(self._connect()) as connection:
            cursor = connection.execute(
                """
                INSERT INTO scans
                    (created_at, command, targets, files, config_digest, exit_code, total,
                     counts, max_severity, duration_ms, result_json, sarif_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
                    command,
                    json.dumps(result.targets, ensure_ascii=False),
                    json.dumps(result.files, ensure_ascii=False),
                    result.config_digest,
                    exit_code,
                    counts["total"],
                    json.dumps(counts, ensure_ascii=False),
                    max_severity.value if max_severity else None,
                    result.duration_ms,
                    result_json,
                    sarif_json,
                ),
            )
            scan_id = int(cursor.lastrowid)
            connection.executemany(
                """
                INSERT INTO findings
                    (scan_id, rule_id, severity, category, server, tool, file, line,
                     title, message, evidence, remediation, fingerprint)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        scan_id,
                        finding.rule_id,
                        finding.severity.value,
                        finding.category,
                        finding.server,
                        finding.tool,
                        finding.file,
                        finding.line,
                        finding.title,
                        finding.message,
                        finding.evidence,
                        finding.remediation,
                        finding.fingerprint,
                    )
                    for finding in result.findings
                ],
            )
            connection.commit()
        return scan_id

    def list_scans(self, limit: int = 20) -> list[dict[str, Any]]:
        with closing(self._connect()) as connection:
            rows = connection.execute(
                """
                SELECT id, created_at, command, targets, exit_code, total, counts,
                       max_severity, duration_ms
                FROM scans ORDER BY id DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        scans: list[dict[str, Any]] = []
        for row in rows:
            scans.append(
                {
                    "id": row["id"],
                    "created_at": row["created_at"],
                    "command": row["command"],
                    "targets": json.loads(row["targets"] or "[]"),
                    "exit_code": row["exit_code"],
                    "total": row["total"],
                    "counts": json.loads(row["counts"] or "{}"),
                    "max_severity": row["max_severity"],
                    "duration_ms": row["duration_ms"],
                }
            )
        return scans

    def get_scan(self, scan_id: int) -> dict[str, Any] | None:
        with closing(self._connect()) as connection:
            row = connection.execute("SELECT * FROM scans WHERE id = ?", (scan_id,)).fetchone()
        if row is None:
            return None
        return {
            "id": row["id"],
            "created_at": row["created_at"],
            "command": row["command"],
            "targets": json.loads(row["targets"] or "[]"),
            "files": json.loads(row["files"] or "[]"),
            "config_digest": row["config_digest"],
            "exit_code": row["exit_code"],
            "counts": json.loads(row["counts"] or "{}"),
            "max_severity": row["max_severity"],
            "duration_ms": row["duration_ms"],
            "result": json.loads(row["result_json"]),
            "sarif": json.loads(row["sarif_json"]),
        }

    def latest(self) -> dict[str, Any] | None:
        with closing(self._connect()) as connection:
            row = connection.execute("SELECT id FROM scans ORDER BY id DESC LIMIT 1").fetchone()
        return self.get_scan(int(row["id"])) if row else None
