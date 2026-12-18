"""FastAPI 应用：EvalBench MVP 全部 HTTP 接口与静态前端。"""
from __future__ import annotations

import hashlib
import json
import shutil
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, Header, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from . import config, services, workbuddy
from .checks import UnknownCheckType
from .db import connect, init_db, json_loads
from .seed import seed_all, verify_fixtures

app = FastAPI(title="个人助理 AI 产品评测台 EvalBench", version="1.0.0")
app.include_router(workbuddy.router)

config.ensure_dirs()
STATIC_DIR = config.STATIC_DIR
PAGES_DIR = STATIC_DIR / "pages"


def db():
    conn = connect()
    return conn


@app.on_event("startup")
async def _startup() -> None:
    if not config.DB_PATH.exists():
        seed_all()
    else:
        init_db()
    workbuddy.initialize()
    workbuddy.start_worker()


@app.on_event("shutdown")
async def _shutdown() -> None:
    await workbuddy.stop_worker()


# ---------------------------------------------------------------- 异常映射

def _error(fn):
    import functools

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except KeyError as e:
            raise HTTPException(404, str(e).strip("'"))
        except PermissionError as e:
            raise HTTPException(403, str(e))
        except ValueError as e:
            raise HTTPException(400, str(e))
        except UnknownCheckType as e:
            raise HTTPException(501, str(e))
    return wrapper


# ---------------------------------------------------------------- 元数据

@app.get("/api/health")
def health():
    return {"status": "ok", "version": app.version, "offline": False,
            "content_dir": str(config.CONTENT_DIR)}


@app.get("/api/meta")
def meta():
    conn = db()
    try:
        tasks = services.get_tasks(conn)
        domains = {}
        for t in tasks:
            domains[t["domain"]] = t["domain_name"]
        return {
            "dimensions": services.get_dimensions(conn),
            "weight_profiles": services.get_weight_profiles(conn),
            "domains": domains,
            "difficulty_weights": {"L1": 1, "L2": 1.5, "L3": 2, "L4": 2.5},
            "evidence_levels": ["E0", "E1", "E2", "E3", "E4"],
            "sample_warning": "DEMO_SYNTHETIC_NOT_REAL_EVALUATION",
        }
    finally:
        conn.close()


# ---------------------------------------------------------------- 产品 / 排行榜

@app.get("/api/products")
def products(role: str | None = None):
    conn = db()
    try:
        return services.get_products(conn, role)
    finally:
        conn.close()


@app.get("/api/products/{pid}")
def product(pid: str):
    conn = db()
    try:
        return services.get_product(conn, pid)
    finally:
        conn.close()


@app.get("/api/leaderboard")
@_error
def leaderboard(profile: str = "enterprise_compliance", project_id: str | None = None,
                reference: bool = False):
    conn = db()
    try:
        return services.leaderboard(conn, profile, project_id, include_reference=reference)
    finally:
        conn.close()


@app.get("/api/products/{pid}/detail")
@_error
def product_detail(pid: str, profile: str = "team_efficiency", project_id: str | None = None):
    conn = db()
    try:
        return services.product_detail(conn, pid, profile, project_id)
    finally:
        conn.close()


# ---------------------------------------------------------------- 任务库

@app.get("/api/tasks")
def tasks(category: str | None = None, level: str | None = None,
          status: str | None = None, q: str | None = None):
    conn = db()
    try:
        return services.get_tasks(conn, category, level, status, q)
    finally:
        conn.close()


@app.get("/api/tasks/{tid}")
@_error
def task_detail(tid: str):
    conn = db()
    try:
        return services.get_task(conn, tid)
    finally:
        conn.close()


@app.get("/api/tasks/{tid}/ground-truth")
@_error
def task_ground_truth(tid: str, x_eval_side: str | None = Header(default=None)):
    """答案键：仅评分端可访问；盲评接口永不返回该数据。"""
    if x_eval_side != "scorer":
        raise HTTPException(403, "ground_truth 仅供评分端（X-Eval-Side: scorer）使用")
    task = services.get_task(db(), tid)
    gt_dir = config.FIXTURES_DIR / "ground_truth"
    files = []
    # manifest 中登记的 ground truth 文件
    manifest = json.loads((config.FIXTURES_DIR / "manifest.json").read_text(encoding="utf-8"))
    entry = manifest.get("tasks", {}).get(tid, {})
    rels = entry.get("ground_truth_files", [])
    for rel in rels:
        p = config.FIXTURES_DIR / rel
        if p.exists():
            item = {"path": rel, "name": p.name, "size": p.stat().st_size}
            if p.suffix.lower() in {".json", ".txt", ".csv"}:
                item["content"] = p.read_text(encoding="utf-8", errors="replace")[:20000]
            files.append(item)
    return {"task_id": tid, "scorer_only": True, "warning": "答案键禁止暴露给被评产品/盲评界面",
            "files": files}


# ---------------------------------------------------------------- fixtures

@app.get("/api/fixtures/verify")
def fixtures_verify():
    return verify_fixtures()


@app.get("/api/fixtures/tasks/{tid}/files")
@_error
def fixture_task_files(tid: str):
    manifest = json.loads((config.FIXTURES_DIR / "manifest.json").read_text(encoding="utf-8"))
    entry = manifest.get("tasks", {}).get(tid)
    if not entry:
        raise HTTPException(404, f"manifest 中无任务 {tid}")
    return entry


@app.get("/api/fixtures/file")
@_error
def fixture_file(path: str, x_eval_side: str | None = Header(default=None)):
    p = (config.FIXTURES_DIR / path).resolve()
    root = config.FIXTURES_DIR.resolve()
    if root not in p.parents and p != root:
        raise HTTPException(400, "非法路径")
    if "ground_truth" in p.parts and x_eval_side != "scorer":
        raise HTTPException(403, "ground_truth 仅评分端可访问")
    if not p.exists() or not p.is_file():
        raise HTTPException(404, "文件不存在")
    return FileResponse(str(p), filename=p.name)


# ---------------------------------------------------------------- 项目

@app.post("/api/projects")
@_error
def create_project(body: dict):
    conn = db()
    try:
        return services.create_project(
            conn, body["name"], body["weight_profile_id"],
            body.get("baseline_cpst"), body.get("hourly_rate"),
            body.get("note", ""), bool(body.get("demo", False)))
    finally:
        conn.close()


@app.get("/api/projects")
def list_projects():
    conn = db()
    try:
        return services.list_projects(conn)
    finally:
        conn.close()


@app.get("/api/projects/{pid}")
@_error
def get_project(pid: str):
    conn = db()
    try:
        return services.get_project(conn, pid)
    finally:
        conn.close()


# ---------------------------------------------------------------- 运行 / 证据 / 评分

@app.post("/api/runs")
@_error
def create_run(body: dict):
    conn = db()
    try:
        return services.create_run(
            conn, body["project_id"], body["product_id"], body["task_id"],
            body.get("run_index"), body.get("started_at"))
    finally:
        conn.close()


@app.get("/api/runs/{rid}")
@_error
def get_run(rid: str, blind: bool = False, reviewer_role: str | None = None):
    conn = db()
    try:
        run = services.get_run(conn, rid, blind=blind)
        if blind:
            # 盲评：评分员只能看到自己角色的评分，看不到对方
            if reviewer_role in ("A", "B"):
                run["reviews"] = [r for r in run["reviews"] if r["reviewer_role"] == reviewer_role]
            run["product"] = {"blind_code": run["blind_code"]}
        return run
    finally:
        conn.close()


@app.get("/api/runs")
def list_runs(project_id: str | None = None, product_id: str | None = None,
              task_id: str | None = None, status: str | None = None):
    conn = db()
    try:
        return services.list_runs(conn, project_id, product_id, task_id, status)
    finally:
        conn.close()


@app.post("/api/runs/{rid}/evidence")
@_error
async def upload_evidence(rid: str, file: UploadFile = File(...),
                          evidence_level: str = Form(...),
                          collected_at: str | None = Form(None),
                          kind: str | None = Form(None),
                          note: str = Form("")):
    conn = db()
    try:
        services.get_run(conn, rid)
        data = await file.read()
        sha = hashlib.sha256(data).hexdigest()
        safe_name = Path(file.filename or "upload.bin").name
        run_dir = config.UPLOAD_DIR / rid
        run_dir.mkdir(parents=True, exist_ok=True)
        dest = run_dir / f"{uuid.uuid4().hex[:10]}_{safe_name}"
        dest.write_bytes(data)
        ext = dest.suffix.lower()
        detected_kind = kind or config.KIND_BY_EXT.get(ext, "other")
        ev = services.add_evidence(conn, rid, safe_name, dest, sha, len(data),
                                   detected_kind, evidence_level, collected_at, note)
        return ev
    finally:
        conn.close()


@app.post("/api/runs/{rid}/auto-checks")
@_error
def auto_checks(rid: str):
    conn = db()
    try:
        return services.run_auto_checks_for_run(conn, rid)
    finally:
        conn.close()


@app.post("/api/runs/{rid}/reviews")
@_error
def submit_review(rid: str, body: dict, reviewer_id: str = Query(...),
                  reviewer_role: str = Query(...)):
    conn = db()
    try:
        return services.submit_review(conn, rid, reviewer_id, reviewer_role, body)
    finally:
        conn.close()


@app.post("/api/runs/{rid}/cost")
@_error
def set_cost(rid: str, body: dict):
    conn = db()
    try:
        return services.set_cost(conn, rid, body)
    finally:
        conn.close()


@app.get("/api/audit")
def audit(entity_type: str | None = None, entity_id: str | None = None):
    conn = db()
    try:
        return services.list_audit(conn, entity_type, entity_id)
    finally:
        conn.close()


# ---------------------------------------------------------------- 报告

@app.get("/api/projects/{pid}/report")
@_error
def report(pid: str):
    conn = db()
    try:
        return services.report_data(conn, pid)
    finally:
        conn.close()


@app.get("/api/reports/{pid}/html", response_class=HTMLResponse)
@_error
def report_html(pid: str):
    conn = db()
    try:
        data = services.report_data(conn, pid)
        from .report_render import render_report_html
        return HTMLResponse(render_report_html(data))
    finally:
        conn.close()


# ---------------------------------------------------------------- 隔离样例库

@app.get("/api/sample/leaderboard")
def sample_leaderboard(profile: str = "team_efficiency"):
    conn = connect(config.SAMPLE_DB_PATH)
    try:
        lb = services.leaderboard(conn, profile)
        sample_doc = json_loads(
            (config.CONTENT_DIR / "sample-data.json").read_text(encoding="utf-8"), {})
        lb["is_sample_data"] = True
        lb["watermark"] = sample_doc.get("sample_warning")
        lb["sample_rollup_declared"] = sample_doc.get("sample_project_rollup", {})
        return lb
    finally:
        conn.close()


@app.get("/api/sample/runs")
def sample_runs():
    conn = connect(config.SAMPLE_DB_PATH)
    try:
        rows = conn.execute("SELECT * FROM runs WHERE is_sample=1").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# ---------------------------------------------------------------- 重置 / 种子

@app.post("/api/admin/reseed")
def reseed():
    stats = seed_all(reset=True)
    return {"ok": True, "stats": stats}


# ---------------------------------------------------------------- 静态前端

@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("leaderboard.html")


@app.get("/healthz")
def healthz():
    return {"ok": True}


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/{page}.html", include_in_schema=False)
def page(page: str):
    # 仅允许已知页面，避免路径穿越
    allowed = {"leaderboard", "product", "tasks", "workbench", "report", "compare", "sample", "workbuddy"}
    if page not in allowed:
        raise HTTPException(404)
    f = PAGES_DIR / f"{page}.html"
    if not f.exists():
        raise HTTPException(404)
    return FileResponse(str(f))
