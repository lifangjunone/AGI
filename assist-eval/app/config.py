"""路径与全局配置。

所有可变数据（SQLite、上传证据）放在项目根目录的 var/ 下；
内容包是只读种子数据，位于 data/content（从共享盘复制而来，不改动源数据）。
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "data" / "content"
FIXTURES_DIR = CONTENT_DIR / "fixtures"
STATIC_DIR = ROOT / "app" / "static"
VAR_DIR = Path(os.environ.get("EVALBENCH_VAR", ROOT / "var"))
UPLOAD_DIR = VAR_DIR / "uploads"
DB_PATH = Path(os.environ.get("EVALBENCH_DB", VAR_DIR / "evalbench.db"))
SAMPLE_DB_PATH = VAR_DIR / "evalbench_sample.db"

# 评分口径常量（与 scoring-guide.md / dimensions.json 对齐）
EVIDENCE_ORDER = {"E0": 0, "E1": 1, "E2": 2, "E3": 3, "E4": 4}
DIMENSION_SCALE_MAX = 5
RUBRIC_SCALE_MAX = 4
PASS_Q = 60.0
PARTIAL_Q_MIN = 40.0
DISAGREE_Q_DIFF = 20.0          # q 分差 > 20 必须仲裁
DIM_DIFF_TRIGGER = 2.0          # 维度 0-5 分差 >= 2 进入裁决
DEFAULT_HOURLY_RATE_CNY = 120.0
DEFAULT_BASELINE_CPST = 25.0    # 开评前锁定的基准 CPST（演示项目可改）

# 证据等级 -> 可支撑的最低形态
EVIDENCE_KIND_REQUIREMENTS = {
    # level: 至少需要出现的证据类别（用于服务端校验标称等级是否成立）
    "E2": {"screenshot", "recording", "billing", "config"},
    "E3": {"export"},
    "E4": {"recording", "log", "export"},
}

KIND_BY_EXT = {
    ".png": "screenshot", ".jpg": "screenshot", ".jpeg": "screenshot",
    ".gif": "screenshot", ".webp": "screenshot",
    ".mp4": "recording", ".mov": "recording", ".mkv": "recording", ".webm": "recording",
    ".mp3": "recording", ".wav": "recording", ".m4a": "recording",
    ".docx": "export", ".xlsx": "export", ".pptx": "export", ".pdf": "export",
    ".csv": "export",
    ".json": "log", ".log": "log", ".txt": "log",
}

NATIVE_EXPORT_EXTS = {".docx", ".xlsx", ".pptx", ".pdf"}


def ensure_dirs() -> None:
    VAR_DIR.mkdir(parents=True, exist_ok=True)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
