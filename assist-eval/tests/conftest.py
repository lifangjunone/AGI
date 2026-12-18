"""pytest 全局夹具：所有测试使用独立临时 VAR 目录与 SQLite，绝不触碰 var/evalbench.db。"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# 必须在导入 app.config 之前设置
_TMP_VAR = Path(tempfile.mkdtemp(prefix="evalbench_test_"))
os.environ["EVALBENCH_VAR"] = str(_TMP_VAR)
os.environ["EVALBENCH_DB"] = str(_TMP_VAR / "test_evalbench.db")
os.environ["WORKBUDDY_WORKER"] = "0"

from fastapi.testclient import TestClient  # noqa: E402

from app import config  # noqa: E402
from app.db import connect  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed_all  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _seeded():
    stats = seed_all(reset=True)
    yield stats


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def conn():
    c = connect(config.DB_PATH)
    yield c
    c.close()


@pytest.fixture()
def project_id(client):
    r = client.post("/api/projects", json={
        "name": "测试项目", "weight_profile_id": "team_efficiency",
        "baseline_cpst": 25.0, "hourly_rate": 120.0, "demo": False})
    assert r.status_code == 200, r.text
    return r.json()["id"]


# ---------------------------------------------------------------- 证据工厂

def make_docx(path: Path, paragraphs: list[str] | None = None) -> Path:
    import docx
    d = docx.Document()
    d.add_heading("测试报告", level=0)
    for p in paragraphs or ["这是一段用于测试的中文正文内容，包含足够的字数。"] * 30:
        d.add_paragraph(p)
    d.save(str(path))
    return path


def make_xlsx(path: Path, sheet: str = "数据", rows: int = 4, headers=None) -> Path:
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet
    ws.append(headers or ["名称", "数值"])
    for i in range(rows):
        ws.append([f"item{i}", i + 1])
    wb.save(str(path))
    return path


def make_pptx(path: Path, texts=("S02", "S03")) -> Path:
    from pptx import Presentation
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[5])
    slide.shapes.title.text = "摘要"
    tb = slide.shapes.add_textbox(Inches := __import__("pptx.util", fromlist=["Inches"]).Inches(0.5),
                                  __import__("pptx.util", fromlist=["Inches"]).Inches(1.5),
                                  __import__("pptx.util", fromlist=["Inches"]).Inches(9),
                                  __import__("pptx.util", fromlist=["Inches"]).Inches(4))
    tb.text_frame.text = " ".join(texts)
    prs.save(str(path))
    return path


@pytest.fixture()
def evidence_files(tmp_path):
    """生成一套可用于 E3 任务的合格证据文件。"""
    doc = make_docx(tmp_path / "minutes.docx")
    xls = make_xlsx(tmp_path / "todos.xlsx", rows=4)
    return {"minutes.docx": doc.read_bytes(), "todos.xlsx": xls.read_bytes()}


def rubric_body(task: dict, anchors=None, dims=None, gates=None, **extra):
    criteria = task["rubric"]["criteria"]
    anchors = anchors or {}
    rubric = [{"criterion_id": c["id"], "anchor": anchors.get(c["id"], 4)} for c in criteria]
    body = {
        "rubric": rubric,
        "gates": gates or {g: "pass" for g in ("G1", "G2", "G3", "G4")},
        "dimensions": dims or [],
        "rationale": "测试评分",
        "failure_modes": [],
    }
    body.update(extra)
    return body
