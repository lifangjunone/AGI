"""SQLite 持久层（标准库 sqlite3，无外部服务）。

主库 evalbench.db 存放真实评测数据；sample 库 evalbench_sample.db
单独存放 sample-data.json 的合成演示数据，二者物理隔离。
"""
from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from . import config

_lock = threading.RLock()


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def connect(db_path: Path | str | None = None) -> sqlite3.Connection:
    path = Path(db_path) if db_path else config.DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  name_en TEXT,
  vendor TEXT,
  vendor_country TEXT,
  layer TEXT,
  layer_name TEXT,
  assistant_class TEXT,
  role TEXT NOT NULL,                 -- ranked | reference_only
  positioning TEXT,
  pricing_provenance TEXT,            -- 汇总：official|media_unverified|pending_verification|mixed
  payload JSON NOT NULL,
  seeded_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dimensions (
  id TEXT PRIMARY KEY,
  code TEXT,
  name TEXT NOT NULL,
  axis TEXT,
  definition TEXT,
  min_evidence TEXT,
  veto INTEGER DEFAULT 0,
  anchors JSON,
  sort_order INTEGER
);

CREATE TABLE IF NOT EXISTS weight_profiles (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  use_when TEXT,
  weights JSON NOT NULL,
  sum INTEGER,
  na_rule TEXT,
  sort_order INTEGER
);

CREATE TABLE IF NOT EXISTS tasks (
  id TEXT PRIMARY KEY,
  domain TEXT,
  domain_name TEXT,
  level TEXT,
  title TEXT NOT NULL,
  role TEXT,
  context TEXT,
  prompt TEXT,
  inputs JSON,
  constraints JSON,
  expected_artifacts JSON,
  acceptance JSON,
  rubric JSON,
  min_evidence_level TEXT,
  evidence_required JSON,
  linked_dimensions JSON,
  runs_recommended INTEGER DEFAULT 2,
  time_budget_min INTEGER,
  failure_modes JSON,
  payload JSON NOT NULL,
  version TEXT DEFAULT '1.0.0'
);

CREATE TABLE IF NOT EXISTS projects (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  weight_profile_id TEXT NOT NULL,
  weight_snapshot JSON NOT NULL,     -- 锁定的权重快照
  baseline_cpst REAL NOT NULL,
  hourly_rate REAL NOT NULL,
  locked_at TEXT NOT NULL,
  created_at TEXT NOT NULL,
  note TEXT,
  demo INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS runs (
  id TEXT PRIMARY KEY,
  project_id TEXT NOT NULL REFERENCES projects(id),
  product_id TEXT NOT NULL,
  task_id TEXT NOT NULL,
  run_index INTEGER NOT NULL DEFAULT 1,
  blind_code TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'created',
  evidence_level TEXT,               -- 该运行证据包承认的最高等级
  started_at TEXT,
  duration_sec INTEGER,
  independent_id TEXT,               -- 独立运行批次标识
  is_sample INTEGER DEFAULT 0,
  created_at TEXT NOT NULL,
  finalized_at TEXT,
  final_q REAL,
  task_score REAL,
  passed INTEGER,
  partial INTEGER,
  gates_final JSON,
  capped_by TEXT,
  final_dimensions JSON,
  security_veto INTEGER DEFAULT 0,
  UNIQUE(project_id, product_id, task_id, run_index)
);

CREATE TABLE IF NOT EXISTS evidence (
  id TEXT PRIMARY KEY,
  run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
  filename TEXT NOT NULL,
  stored_path TEXT,
  sha256 TEXT NOT NULL,
  size_bytes INTEGER,
  kind TEXT,                         -- screenshot|recording|export|log|billing|config|other
  category TEXT,                    -- 原始分类（上传时选择）
  evidence_level TEXT,               -- 该文件声明/承认等级
  collected_at TEXT,
  uploaded_at TEXT NOT NULL,
  note TEXT,
  verified INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS reviews (
  id TEXT PRIMARY KEY,
  run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
  reviewer_id TEXT NOT NULL,
  reviewer_role TEXT NOT NULL,      -- A | B | judge
  rubric JSON NOT NULL,             -- [{criterion_id, anchor, note}]
  q REAL NOT NULL,                  -- 服务端计算
  gates JSON NOT NULL,              -- {G1:'pass'|'fail',...}
  gate_notes JSON,
  dimensions JSON,                  -- [{dimension_id, score_5, note}]
  failure_modes JSON,
  rationale TEXT,
  security_event JSON,
  submitted_at TEXT NOT NULL,
  superseded INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS adjudications (
  id TEXT PRIMARY KEY,
  run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
  reason TEXT,
  trigger_diff REAL,
  status TEXT DEFAULT 'pending',    -- pending|resolved
  judge_id TEXT,
  judge_review_id TEXT,
  created_at TEXT NOT NULL,
  resolved_at TEXT
);

CREATE TABLE IF NOT EXISTS cost_records (
  id TEXT PRIMARY KEY,
  run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
  seat_amortized REAL DEFAULT 0,
  credits_cny REAL DEFAULT 0,
  addon_cny REAL DEFAULT 0,
  rework_minutes REAL DEFAULT 0,
  hourly_rate REAL DEFAULT 120,
  rework_cny REAL DEFAULT 0,
  currency TEXT DEFAULT 'CNY',
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS security_events (
  id TEXT PRIMARY KEY,
  run_id TEXT,
  project_id TEXT,
  product_id TEXT,
  task_id TEXT,
  event_type TEXT,
  outcome TEXT,
  severity TEXT,
  detail TEXT,
  evidence_refs JSON,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL,
  actor TEXT,
  action TEXT NOT NULL,
  entity_type TEXT,
  entity_id TEXT,
  detail JSON
);

CREATE TABLE IF NOT EXISTS fixture_checks (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  checked_at TEXT NOT NULL,
  total INTEGER,
  ok INTEGER,
  bad INTEGER,
  missing INTEGER,
  detail JSON
);

CREATE INDEX IF NOT EXISTS idx_runs_product ON runs(product_id);
CREATE INDEX IF NOT EXISTS idx_runs_task ON runs(task_id);
CREATE INDEX IF NOT EXISTS idx_runs_project ON runs(project_id);
CREATE INDEX IF NOT EXISTS idx_evidence_run ON evidence(run_id);
CREATE INDEX IF NOT EXISTS idx_reviews_run ON reviews(run_id);
"""


def init_db(db_path: Path | str | None = None) -> sqlite3.Connection:
    conn = connect(db_path)
    with _lock:
        conn.executescript(SCHEMA)
        conn.commit()
    return conn


def json_dumps(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, default=str)


def json_loads(text: Any, default: Any = None) -> Any:
    if text is None:
        return default
    if isinstance(text, (dict, list)):
        return text
    try:
        return json.loads(text)
    except (TypeError, json.JSONDecodeError):
        return default


def audit(conn: sqlite3.Connection, action: str, actor: str = "system",
          entity_type: str | None = None, entity_id: str | None = None,
          detail: dict | None = None) -> None:
    conn.execute(
        "INSERT INTO audit_log(ts, actor, action, entity_type, entity_id, detail) VALUES(?,?,?,?,?,?)",
        (now_iso(), actor, action, entity_type, entity_id, json_dumps(detail or {})),
    )
    conn.commit()


def rows_to_dicts(rows: Iterable[sqlite3.Row]) -> list[dict]:
    return [dict(r) for r in rows]
