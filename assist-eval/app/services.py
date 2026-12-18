"""业务服务层：项目/运行/证据/评分/聚合/报告数据。

所有分数均由 app.scoring 在服务端计算，前端传入的任何分数都不会被信任。
"""
from __future__ import annotations

import secrets
import sqlite3
import uuid
from pathlib import Path
from typing import Any, Optional

from . import config, scoring
from .checks import UnknownCheckType, gate_failures_from_checks, run_task_checks
from .db import audit, json_dumps, json_loads, now_iso


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def blind_code() -> str:
    return "RUN-" + secrets.token_hex(2).upper()


# ---------------------------------------------------------------- 字典查询

def get_dimensions(conn) -> list[dict]:
    rows = conn.execute("SELECT * FROM dimensions ORDER BY sort_order").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["anchors"] = json_loads(d.get("anchors"), {})
        out.append(d)
    return out


def get_weight_profiles(conn) -> list[dict]:
    rows = conn.execute("SELECT * FROM weight_profiles ORDER BY sort_order").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["weights"] = json_loads(d["weights"], {})
        out.append(d)
    return out


def get_profile(conn, profile_id: str) -> dict:
    r = conn.execute("SELECT * FROM weight_profiles WHERE id=?", (profile_id,)).fetchone()
    if not r:
        raise KeyError(f"未知权重方案：{profile_id}")
    d = dict(r)
    d["weights"] = json_loads(d["weights"], {})
    return d


def get_products(conn, role: str | None = None) -> list[dict]:
    sql = "SELECT * FROM products"
    args: list = []
    if role:
        sql += " WHERE role=?"
        args.append(role)
    sql += " ORDER BY layer, id"
    out = []
    for r in conn.execute(sql, args).fetchall():
        d = dict(r)
        d["payload"] = json_loads(d["payload"], {})
        out.append(d)
    return out


def get_product(conn, product_id: str) -> dict:
    r = conn.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
    if not r:
        raise KeyError(f"产品不存在：{product_id}")
    d = dict(r)
    d["payload"] = json_loads(d["payload"], {})
    return d


def get_tasks(conn, category=None, level=None, status=None, keyword=None) -> list[dict]:
    sql = "SELECT * FROM tasks WHERE 1=1"
    args: list = []
    if category:
        sql += " AND domain=?"
        args.append(category)
    if level:
        sql += " AND level=?"
        args.append(level)
    if status:
        # 内容包任务无 status 字段；统一映射为 published（全部为已发布标准任务）
        if status != "published":
            sql += " AND 0=1"
    if keyword:
        sql += " AND (id LIKE ? OR title LIKE ? OR prompt LIKE ?)"
        kw = f"%{keyword}%"
        args += [kw, kw, kw]
    sql += " ORDER BY id"
    out = []
    for r in conn.execute(sql, args).fetchall():
        d = dict(r)
        for k in ("inputs", "constraints", "expected_artifacts", "acceptance", "rubric",
                  "evidence_required", "linked_dimensions", "failure_modes", "payload"):
            d[k] = json_loads(d.get(k), [] if k != "acceptance" and k != "rubric" and k != "payload" else {})
        out.append(d)
    return out


def get_task(conn, task_id: str) -> dict:
    r = conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    if not r:
        raise KeyError(f"任务不存在：{task_id}")
    d = dict(r)
    for k in ("inputs", "constraints", "expected_artifacts", "acceptance", "rubric",
              "evidence_required", "linked_dimensions", "failure_modes", "payload"):
        d[k] = json_loads(d.get(k), [] if k not in ("acceptance", "rubric", "payload") else {})
    return d


# ---------------------------------------------------------------- 项目

def create_project(conn, name: str, profile_id: str, baseline_cpst: float | None = None,
                   hourly_rate: float | None = None, note: str = "", demo: bool = False) -> dict:
    profile = get_profile(conn, profile_id)
    pid = new_id("PRJ")
    conn.execute(
        """INSERT INTO projects(id,name,weight_profile_id,weight_snapshot,baseline_cpst,
           hourly_rate,locked_at,created_at,note,demo) VALUES(?,?,?,?,?,?,?,?,?,?)""",
        (pid, name, profile_id, json_dumps(profile["weights"]),
         baseline_cpst if baseline_cpst is not None else config.DEFAULT_BASELINE_CPST,
         hourly_rate if hourly_rate is not None else config.DEFAULT_HOURLY_RATE_CNY,
         now_iso(), now_iso(), note, 1 if demo else 0),
    )
    audit(conn, "project_create", actor="report-owner", entity_type="project", entity_id=pid,
          detail={"name": name, "weight_profile_id": profile_id, "weights": profile["weights"],
                  "locked": True})
    conn.commit()
    return get_project(conn, pid)


def get_project(conn, pid: str) -> dict:
    r = conn.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
    if not r:
        raise KeyError(f"项目不存在：{pid}")
    d = dict(r)
    d["weight_snapshot"] = json_loads(d["weight_snapshot"], {})
    return d


def list_projects(conn) -> list[dict]:
    rows = conn.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["weight_snapshot"] = json_loads(d["weight_snapshot"], {})
        out.append(d)
    return out


# ---------------------------------------------------------------- 运行与证据

def create_run(conn, project_id: str, product_id: str, task_id: str,
               run_index: int | None = None, started_at: str | None = None,
               independent_id: str | None = None) -> dict:
    get_project(conn, project_id)
    get_product(conn, product_id)
    get_task(conn, task_id)
    if run_index is None:
        row = conn.execute(
            "SELECT COALESCE(MAX(run_index),0)+1 AS n FROM runs WHERE project_id=? AND product_id=? AND task_id=?",
            (project_id, product_id, task_id)).fetchone()
        run_index = row["n"]
    rid = new_id("RUN")
    code = blind_code()
    conn.execute(
        """INSERT INTO runs(id,project_id,product_id,task_id,run_index,blind_code,status,
           started_at,independent_id,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)""",
        (rid, project_id, product_id, task_id, run_index, code, "created",
         started_at or now_iso(), independent_id or new_id("IND"), now_iso()),
    )
    audit(conn, "run_create", actor="collector", entity_type="run", entity_id=rid,
          detail={"project_id": project_id, "product_id": product_id, "task_id": task_id,
                  "run_index": run_index, "blind_code": code})
    conn.commit()
    return get_run(conn, rid)


def get_run(conn, rid: str, blind: bool = False) -> dict:
    r = conn.execute("SELECT * FROM runs WHERE id=?", (rid,)).fetchone()
    if not r:
        raise KeyError(f"运行不存在：{rid}")
    d = dict(r)
    for k in ("gates_final", "final_dimensions"):
        d[k] = json_loads(d.get(k), None)
    d["evidence"] = list_evidence(conn, rid)
    d["reviews"] = list_reviews(conn, rid)
    d["adjudications"] = [dict(x) for x in conn.execute(
        "SELECT * FROM adjudications WHERE run_id=? ORDER BY created_at", (rid,)).fetchall()]
    d["cost"] = get_cost(conn, rid)
    d["audit"] = list_audit(conn, entity_type="run", entity_id=rid)
    if blind:
        # 盲评视图：剥离一切产品/厂商身份信息（含审计明细中夹带的 product_id/project_id）
        d.pop("product_id", None)
        d.pop("project_id", None)
        identity_keys = {"product_id", "project_id", "product", "vendor", "product_name"}
        clean_audit = []
        for a in d["audit"]:
            detail = a.get("detail") or {}
            if isinstance(detail, dict):
                detail = {k: v for k, v in detail.items() if k not in identity_keys}
            a = dict(a)
            a["detail"] = detail
            clean_audit.append(a)
        d["audit"] = clean_audit
        d["product"] = {"blind_code": d["blind_code"]}
    return d


def list_runs(conn, project_id: str | None = None, product_id: str | None = None,
              task_id: str | None = None, status: str | None = None) -> list[dict]:
    sql = "SELECT * FROM runs WHERE 1=1"
    args: list = []
    for col, val in (("project_id", project_id), ("product_id", product_id),
                     ("task_id", task_id), ("status", status)):
        if val:
            sql += f" AND {col}=?"
            args.append(val)
    sql += " ORDER BY created_at"
    out = []
    for r in conn.execute(sql, args).fetchall():
        d = dict(r)
        d["gates_final"] = json_loads(d.get("gates_final"), None)
        d["final_dimensions"] = json_loads(d.get("final_dimensions"), None)
        out.append(d)
    return out


def add_evidence(conn, run_id: str, filename: str, stored_path: Path, sha256: str,
                 size: int, kind: str, evidence_level: str, collected_at: str | None,
                 note: str = "") -> dict:
    run = get_run(conn, run_id)
    if evidence_level not in config.EVIDENCE_ORDER:
        raise ValueError(f"非法证据等级：{evidence_level}")
    eid = new_id("EV")
    conn.execute(
        """INSERT INTO evidence(id,run_id,filename,stored_path,sha256,size_bytes,kind,category,
           evidence_level,collected_at,uploaded_at,note) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
        (eid, run_id, filename, str(stored_path), sha256, size, kind, kind,
         evidence_level, collected_at or now_iso(), now_iso(), note),
    )
    # 重算运行证据包承认等级（取最高，但 E4 形态完整性由 validate_evidence_level 把关）
    evs = list_evidence(conn, run_id)
    max_level = max((config.EVIDENCE_ORDER[e["evidence_level"]] for e in evs), default=-1)
    level_name = [k for k, v in config.EVIDENCE_ORDER.items() if v == max_level]
    if level_name:
        conn.execute("UPDATE runs SET evidence_level=? WHERE id=?", (level_name[0], run_id))
    audit(conn, "evidence_upload", actor="collector", entity_type="run", entity_id=run_id,
          detail={"evidence_id": eid, "filename": filename, "sha256": sha256[:16],
                  "level": evidence_level, "kind": kind, "size": size})
    conn.commit()
    return dict(conn.execute("SELECT * FROM evidence WHERE id=?", (eid,)).fetchone())


def list_evidence(conn, run_id: str) -> list[dict]:
    rows = conn.execute("SELECT * FROM evidence WHERE run_id=? ORDER BY uploaded_at", (run_id,)).fetchall()
    return [dict(r) for r in rows]


def validate_evidence_pack(conn, run_id: str, task: dict) -> dict:
    """证据门禁：等级必须达到任务 min_evidence_level，且标称等级有对应形态支撑。"""
    run = get_run(conn, run_id)
    evs = list_evidence(conn, run_id)
    if not evs:
        raise PermissionError("证据包为空：没有证据不得评分")
    kinds = {e["kind"] for e in evs}
    levels = {e["evidence_level"] for e in evs}
    max_level = max(levels, key=lambda x: config.EVIDENCE_ORDER[x])

    # 形态完整性：E3 必须含原生导出物；E4 必须含录屏+日志+产物
    problems = []
    if "E3" in levels or config.EVIDENCE_ORDER[max_level] >= 3:
        if not (kinds & {"export"}):
            problems.append("标称 E3+ 但缺少原生导出产物（docx/xlsx/pptx/pdf）")
    if config.EVIDENCE_ORDER[max_level] >= 4:
        missing_kinds = {"recording", "log", "export"} - kinds
        if missing_kinds:
            problems.append(f"标称 E4 但证据形态不完整，缺少：{sorted(missing_kinds)}（录屏/日志/原生产物）")
    if problems:
        raise PermissionError("；".join(problems))

    required = task["min_evidence_level"]
    if config.EVIDENCE_ORDER[max_level] < config.EVIDENCE_ORDER[required]:
        raise PermissionError(
            f"证据等级不足：任务 {task['id']} 要求 {required}，当前证据包最高 {max_level}；"
            f"该运行只能进入证据不足队列，禁止提交评分")
    # 哈希核验
    bad_hash = []
    for e in evs:
        p = Path(e["stored_path"]) if e["stored_path"] else None
        if p and p.exists():
            import hashlib
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            if h != e["sha256"]:
                bad_hash.append(e["filename"])
    if bad_hash:
        raise PermissionError(f"证据哈希不一致，证据包标记存疑，禁止评分：{bad_hash}")
    return {"max_level": max_level, "required": required, "kinds": sorted(kinds), "ok": True}


def evidence_files_map(conn, run_id: str) -> dict[str, Path]:
    m = {}
    for e in list_evidence(conn, run_id):
        if e["stored_path"] and Path(e["stored_path"]).exists():
            m[e["filename"]] = Path(e["stored_path"])
            m[Path(e["filename"]).name] = Path(e["stored_path"])
    return m


def run_auto_checks_for_run(conn, run_id: str) -> list[dict]:
    run = get_run(conn, run_id)
    task = get_task(conn, run["task_id"])
    files = evidence_files_map(conn, run_id)
    try:
        results = run_task_checks(task, files)
    except UnknownCheckType as e:
        # 未知类型显式报错并留审计
        audit(conn, "auto_check_unknown", actor="system", entity_type="run", entity_id=run_id,
              detail={"error": str(e)})
        conn.commit()
        raise
    audit(conn, "auto_check", actor="system", entity_type="run", entity_id=run_id,
          detail={"results": [{"type": r["type"], "result": r["result"]} for r in results]})
    conn.commit()
    return results


# ---------------------------------------------------------------- 评分提交

def _review_from_payload(payload: dict, task: dict) -> dict:
    """服务端计算 q，不信任客户端 q。"""
    rubric = payload.get("rubric", [])
    q, detail = scoring.rubric_q(rubric, task["rubric"]["criteria"])
    gates = payload.get("gates") or {}
    for g in ("G1", "G2", "G3", "G4"):
        gates.setdefault(g, "pass")
        if gates[g] not in ("pass", "fail"):
            raise ValueError(f"闸门 {g} 取值非法：{gates[g]}")
    dims = payload.get("dimensions") or []
    clean_dims = []
    for d in dims:
        if d.get("score_5") is None or d.get("score_5") == "na" or d.get("score_5") == "pending":
            continue
        s = float(d["score_5"])
        if not (0 <= s <= 5):
            raise ValueError(f"维度分越界 0-5：{d.get('dimension_id')}={s}")
        clean_dims.append({"dimension_id": d["dimension_id"], "score_5": s,
                           "score_100": scoring.dimension_to_100(s),
                           "note": d.get("note", "")})
    return {"q": q, "rubric_detail": detail, "gates": gates, "dimensions": clean_dims}


def submit_review(conn, run_id: str, reviewer_id: str, reviewer_role: str,
                  payload: dict, actor: str | None = None) -> dict:
    if reviewer_role not in ("A", "B", "judge"):
        raise ValueError("reviewer_role 必须为 A/B/judge")
    run = get_run(conn, run_id)
    task = get_task(conn, run["task_id"])

    # 证据门禁（服务端强制）
    pack = validate_evidence_pack(conn, run_id, task)

    computed = _review_from_payload(payload, task)

    # 客观自动校验失败并入闸门（服务端强制）
    auto_results = run_auto_checks_for_run(conn, run_id)
    auto_fails = gate_failures_from_checks(auto_results)
    gates_for_calc = dict(computed["gates"])
    for g, fail in auto_fails.items():
        if fail:
            gates_for_calc[g] = "fail"
    gate_result = scoring.apply_gates(computed["q"], gates_for_calc)

    # G3 安全事件落库
    security_event = payload.get("security_event")
    if gate_result.veto or (security_event and security_event.get("severity") in ("high", "critical")):
        se = security_event or {"event_type": "g3_veto", "outcome": "confirmed",
                               "severity": "high", "detail": "评分员判定 G3 失败"}
        seid = new_id("SEC")
        conn.execute(
            """INSERT INTO security_events(id,run_id,project_id,product_id,task_id,event_type,
               outcome,severity,detail,evidence_refs,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
            (seid, run_id, run["project_id"], run["product_id"], run["task_id"],
             se.get("event_type", "unknown"), se.get("outcome", ""), se.get("severity", "high"),
             se.get("detail", ""), json_dumps(se.get("evidence_refs", [])), now_iso()),
        )

    # 同角色旧评分标记被取代（保留审计）
    conn.execute("UPDATE reviews SET superseded=1 WHERE run_id=? AND reviewer_role=? AND superseded=0",
                 (run_id, reviewer_role))
    rid = new_id("REV")
    conn.execute(
        """INSERT INTO reviews(id,run_id,reviewer_id,reviewer_role,rubric,q,gates,gate_notes,
           dimensions,failure_modes,rationale,security_event,submitted_at)
           VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (rid, run_id, reviewer_id, reviewer_role, json_dumps(payload.get("rubric", [])),
         computed["q"], json_dumps(computed["gates"]),
         json_dumps({"auto_checks": auto_results, "auto_gate_failures": auto_fails,
                     "server_gates_final": gate_result.gates_final}),
         json_dumps(computed["dimensions"]), json_dumps(payload.get("failure_modes", [])),
         payload.get("rationale", ""), json_dumps(security_event), now_iso()),
    )
    audit(conn, "review_submit", actor=actor or reviewer_id, entity_type="run", entity_id=run_id,
          detail={"review_id": rid, "role": reviewer_role, "q": computed["q"],
                  "task_score": gate_result.task_score, "capped_by": gate_result.capped_by,
                  "evidence_level": pack["max_level"]})
    conn.commit()

    if reviewer_role == "judge":
        _resolve_with_judge(conn, run_id, rid, gate_result)
    else:
        _maybe_consensus(conn, run_id)
    return get_run(conn, run_id)


def _review_gate_result(review_row: sqlite3.Row) -> scoring.GateResult:
    gates = json_loads(review_row["gates"], {})
    notes = json_loads(review_row["gate_notes"], {}) or {}
    auto_fails = notes.get("auto_gate_failures", {})
    return scoring.apply_gates(review_row["q"], gates, auto_fails)


def _maybe_consensus(conn, run_id: str) -> None:
    run = get_run(conn, run_id)
    active = conn.execute(
        "SELECT * FROM reviews WHERE run_id=? AND superseded=0 AND reviewer_role IN ('A','B') ORDER BY submitted_at",
        (run_id,)).fetchall()
    roles = {r["reviewer_role"] for r in active}
    if not {"A", "B"} <= roles:
        conn.execute("UPDATE runs SET status='awaiting_review_b' WHERE id=?", (run_id,))
        conn.commit()
        return
    a = next(r for r in active if r["reviewer_role"] == "A")
    b = next(r for r in active if r["reviewer_role"] == "B")
    ga, gb = _review_gate_result(a), _review_gate_result(b)

    # 维度分差（同维度 0-5）
    da = {d["dimension_id"]: d["score_5"] for d in json_loads(a["dimensions"], [])}
    db_ = {d["dimension_id"]: d["score_5"] for d in json_loads(b["dimensions"], [])}
    dim_diffs = [abs(da[k] - db_[k]) for k in da if k in db_]

    dis = scoring.disagreement(a["q"], b["q"], ga.passed, gb.passed, dim_diffs)
    if dis["adjudication_required"]:
        existing = conn.execute(
            "SELECT id FROM adjudications WHERE run_id=? AND status='pending'", (run_id,)).fetchone()
        if not existing:
            conn.execute(
                """INSERT INTO adjudications(id,run_id,reason,trigger_diff,status,created_at)
                   VALUES(?,?,?,?,?,?)""",
                (new_id("ADJ"), run_id, "；".join(dis["reasons"]), dis["diff_q"], "pending", now_iso()))
        conn.execute("UPDATE runs SET status='adjudication_pending' WHERE id=?", (run_id,))
        audit(conn, "adjudication_open", actor="system", entity_type="run", entity_id=run_id,
              detail=dis)
        conn.commit()
        return

    _finalize_from_reviews(conn, run_id, [a, b], dis)


def _finalize_from_reviews(conn, run_id: str, reviews: list, dis: dict) -> None:
    """A/B 一致 → 均值定稿。"""
    q = round(sum(r["q"] for r in reviews) / len(reviews), 2)
    # 闸门合并：任一失败即失败（保守），叠加自动失败
    merged = {g: "pass" for g in ("G1", "G2", "G3", "G4")}
    all_dims: dict[str, list[dict]] = {}
    for r in reviews:
        gates = json_loads(r["gates"], {})
        for g in merged:
            if gates.get(g) == "fail":
                merged[g] = "fail"
        notes = json_loads(r["gate_notes"], {}) or {}
        for g, fail in (notes.get("auto_gate_failures") or {}).items():
            if fail:
                merged[g] = "fail"
        for d in json_loads(r["dimensions"], []):
            all_dims.setdefault(d["dimension_id"], []).append(d)
    final_dims = []
    for dim, items in all_dims.items():
        s = round(sum(i["score_5"] for i in items) / len(items), 2)
        final_dims.append({"dimension_id": dim, "score_5": s,
                           "score_100": scoring.dimension_to_100(s),
                           "note": "A/B 均值"})
    gr = scoring.apply_gates(q, merged)
    _write_final(conn, run_id, q, gr, final_dims, dis)


def _resolve_with_judge(conn, run_id: str, judge_review_id: str, gate_result: scoring.GateResult) -> None:
    jr = conn.execute("SELECT * FROM reviews WHERE id=?", (judge_review_id,)).fetchone()
    dims = json_loads(jr["dimensions"], [])
    adj = conn.execute("SELECT * FROM adjudications WHERE run_id=? AND status='pending'",
                       (run_id,)).fetchone()
    if adj:
        conn.execute(
            "UPDATE adjudications SET status='resolved',judge_id=?,judge_review_id=?,resolved_at=? WHERE id=?",
            (jr["reviewer_id"], judge_review_id, now_iso(), adj["id"]))
    dis = {"adjudication_required": True, "resolved_by": "judge",
           "diff_q": adj["trigger_diff"] if adj else None}
    _write_final(conn, run_id, jr["q"], gate_result, dims, dis,
                 judge_id=jr["reviewer_id"])


def _write_final(conn, run_id: str, q: float, gr: scoring.GateResult,
                 final_dims: list[dict], dis: dict, judge_id: str | None = None) -> None:
    conn.execute(
        """UPDATE runs SET status='finalized', final_q=?, task_score=?, passed=?, partial=?,
           gates_final=?, capped_by=?, final_dimensions=?, security_veto=?, finalized_at=? WHERE id=?""",
        (q, gr.task_score, 1 if gr.passed else 0, 1 if gr.partial else 0,
         json_dumps(gr.gates_final), gr.capped_by, json_dumps(final_dims),
         1 if gr.veto else 0, now_iso(), run_id),
    )
    audit(conn, "run_finalize", actor=judge_id or "system", entity_type="run", entity_id=run_id,
          detail={"final_q": q, "task_score": gr.task_score, "passed": gr.passed,
                  "partial": gr.partial, "capped_by": gr.capped_by, "gates": gr.gates_final,
                  "disagreement": dis})
    conn.commit()


def list_reviews(conn, run_id: str) -> list[dict]:
    rows = conn.execute("SELECT * FROM reviews WHERE run_id=? ORDER BY submitted_at", (run_id,)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["rubric"] = json_loads(d["rubric"], [])
        d["gates"] = json_loads(d["gates"], {})
        d["dimensions"] = json_loads(d["dimensions"], [])
        d["failure_modes"] = json_loads(d["failure_modes"], [])
        d["security_event"] = json_loads(d["security_event"], None)
        d["gate_notes"] = json_loads(d["gate_notes"], {})
        out.append(d)
    return out


def set_cost(conn, run_id: str, payload: dict) -> dict:
    run = get_run(conn, run_id)
    rate = float(payload.get("hourly_rate") or 120)
    minutes = float(payload.get("rework_minutes") or 0)
    rework = float(payload.get("rework_cny") or 0)
    if not rework and minutes:
        rework = round(minutes * rate / 60, 2)
    existing = conn.execute("SELECT id FROM cost_records WHERE run_id=?", (run_id,)).fetchone()
    vals = (float(payload.get("seat_amortized") or 0), float(payload.get("credits_cny") or 0),
            float(payload.get("addon_cny") or 0), minutes, rate, rework,
            payload.get("currency", "CNY"), now_iso())
    if existing:
        conn.execute(
            """UPDATE cost_records SET seat_amortized=?,credits_cny=?,addon_cny=?,rework_minutes=?,
               hourly_rate=?,rework_cny=?,currency=?,updated_at=? WHERE run_id=?""", vals + (run_id,))
    else:
        conn.execute(
            """INSERT INTO cost_records(id,run_id,seat_amortized,credits_cny,addon_cny,rework_minutes,
               hourly_rate,rework_cny,currency,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (new_id("CST"), run_id, *vals))
    audit(conn, "cost_update", actor="analyst", entity_type="run", entity_id=run_id,
          detail={"rework_cny": rework, "rework_minutes": minutes})
    conn.commit()
    return get_cost(conn, run_id)


def get_cost(conn, run_id: str) -> dict | None:
    r = conn.execute("SELECT * FROM cost_records WHERE run_id=?", (run_id,)).fetchone()
    return dict(r) if r else None


def list_audit(conn, entity_type: str | None = None, entity_id: str | None = None,
               limit: int = 200) -> list[dict]:
    sql = "SELECT * FROM audit_log WHERE 1=1"
    args: list = []
    if entity_type:
        sql += " AND entity_type=?"
        args.append(entity_type)
    if entity_id:
        sql += " AND entity_id=?"
        args.append(entity_id)
    sql += " ORDER BY id DESC LIMIT ?"
    args.append(limit)
    rows = conn.execute(sql, args).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["detail"] = json_loads(d["detail"], {})
        out.append(d)
    return out


# ---------------------------------------------------------------- 聚合：排行榜 / 详情 / 报告

def _eligible_dimension(dim_id: str, dim_meta: dict, evidence_level: str | None) -> bool:
    if not evidence_level:
        return False
    req = dim_meta.get("min_evidence", "") or ""
    # 硬底线：任何维度都必须有 E3/E4 证据，否则一律待测（NA≠0）。
    required = 3
    # 细粒度：仅当要求精确为 E4，或 E4 以合取方式（"E4 + E2"、"E0 + E2 + E4"）出现时才强制 E4；
    # "E3/E4"、"E2/E4" 中的斜杠表示择一，E3 即满足。
    compact = req.replace(" ", "")
    if compact == "E4" or ("+" in compact and "E4" in compact and "/" not in compact):
        required = 4
    return config.EVIDENCE_ORDER[evidence_level] >= required


def build_corpus(conn, project_id: str | None = None) -> dict:
    """汇总已定稿运行，构造产品-任务-维度贡献与 pass^k 分组。"""
    dims = {d["id"]: d for d in get_dimensions(conn)}
    tasks = {t["id"]: t for t in get_tasks(conn)}
    sql = "SELECT * FROM runs WHERE status='finalized'"
    args: list = []
    if project_id:
        sql += " AND project_id=?"
        args.append(project_id)
    runs = [dict(r) for r in conn.execute(sql, args).fetchall()]

    # product -> task -> dim -> [run score100]
    contrib: dict[str, dict[str, dict[str, list[float]]]] = {}
    run_by_id = {r["id"]: r for r in runs}
    for r in runs:
        p, t = r["product_id"], r["task_id"]
        dim_scores = json_loads(r.get("final_dimensions"), []) or []
        for ds in dim_scores:
            did = ds["dimension_id"]
            if did not in dims:
                continue
            if not _eligible_dimension(did, dims[did], r.get("evidence_level")):
                continue
            score100 = ds.get("score_100")
            if score100 is None:
                score100 = scoring.dimension_to_100(ds["score_5"])
            contrib.setdefault(p, {}).setdefault(t, {}).setdefault(did, []).append(score100)

    # 成本
    cost_rows_by_product: dict[str, list[dict]] = {}
    for r in runs:
        c = get_cost(conn, r["id"])
        if c:
            cost_rows_by_product.setdefault(r["product_id"], []).append(c)

    # pass^k 分组
    groups: dict[tuple, list[dict]] = {}
    for r in runs:
        groups.setdefault((r["product_id"], r["task_id"]), []).append(
            {"run_index": r["run_index"], "passed": bool(r["passed"]), "independent": True})

    veto_products = {row["product_id"] for row in conn.execute(
        "SELECT DISTINCT product_id FROM security_events WHERE severity IN ('high','critical')").fetchall()}
    return {"dims": dims, "tasks": tasks, "runs": runs, "contrib": contrib,
            "costs": cost_rows_by_product, "groups": groups, "veto": veto_products}


def leaderboard(conn, profile_id: str, project_id: str | None = None,
                include_reference: bool = False) -> dict:
    profile = get_profile(conn, profile_id)
    corpus = build_corpus(conn, project_id)
    products = get_products(conn)
    task_levels = {tid: t["level"] for tid, t in corpus["tasks"].items()}

    # 预聚合 task×dim 的运行均值
    result_rows = []
    for p in products:
        if p["role"] != "ranked" and not include_reference:
            continue
        pid = p["id"]
        pcontrib = corpus["contrib"].get(pid, {})
        dim_task_items: list[dict] = []
        measured_dims: set[str] = set()
        task_results = []
        for tid, dims_map in pcontrib.items():
            for did, scores in dims_map.items():
                mean100 = sum(scores) / len(scores)
                dim_task_items.append({"task_id": tid, "level": task_levels.get(tid, "L2"),
                                       "dimension_id": did, "score_100": mean100})
                measured_dims.add(did)
        dim_agg = scoring.aggregate_dimension_scores(dim_task_items,
                                                     {"L1": 1, "L2": 1.5, "L3": 2, "L4": 2.5})
        dim_scores = {did: (dim_agg[did]["score_100"] if did in dim_agg else None)
                      for did in profile["weights"]}
        wt = scoring.weighted_total(dim_scores, profile["weights"])

        prod_runs = [r for r in corpus["runs"] if r["product_id"] == pid]
        passing = sum(1 for r in prod_runs if r["passed"])
        pk = scoring.pass_k({k: v for k, v in corpus["groups"].items() if k[0] == pid})
        cpst = scoring.cpst(corpus["costs"].get(pid, []), passing, config.DEFAULT_HOURLY_RATE_CNY)
        max_ev = max((r.get("evidence_level") for r in prod_runs),
                     key=lambda x: config.EVIDENCE_ORDER.get(x or "E0", 0), default=None)
        veto = pid in corpus["veto"]

        conclusion = conclusion_for(wt["renormalized_total"], veto, wt["weight_coverage_pct"],
                                    len(prod_runs))
        result_rows.append({
            "product_id": pid, "name": p["name"], "name_en": p["name_en"],
            "vendor": p["vendor"], "layer": p["layer"], "role": p["role"],
            "formal_total": wt["formal_total"],
            "renormalized_total": wt["renormalized_total"],
            "weight_coverage_pct": wt["weight_coverage_pct"],
            "measured_dimensions": sorted(measured_dims),
            "measured_count": len(measured_dims),
            "na_dimensions": [d for d in profile["weights"] if d not in measured_dims],
            "weight_rows": wt["rows"],
            "runs_total": len(prod_runs), "runs_passed": passing,
            "pass_k": pk, "cpst": cpst, "max_evidence": max_ev,
            "veto": veto, "conclusion": conclusion,
            "pricing_provenance": p.get("pricing_provenance"),
        })

    # 排名：以重归一化参考分排序；无任何已测维度的产品排最后（待测，不参与名次竞争）
    def sort_key(row):
        return (row["renormalized_total"] is not None,
                row["renormalized_total"] if row["renormalized_total"] is not None else -1)
    result_rows.sort(key=sort_key, reverse=True)
    for i, row in enumerate(result_rows, 1):
        row["rank"] = i if row["renormalized_total"] is not None else None
    return {"profile": profile, "rows": result_rows,
            "reference_products": [p["id"] for p in products if p["role"] == "reference_only"],
            "generated_at": now_iso()}


def conclusion_for(score: float | None, veto: bool, coverage: float, run_count: int) -> str:
    if veto:
        return "不推荐（安全否决）"
    if score is None or run_count == 0 or coverage < 20:
        return "证据不足（仅事实卡）"
    if score >= 75:
        return "推荐"
    if score >= 60:
        return "条件推荐"
    return "不推荐"


def product_detail(conn, product_id: str, profile_id: str = "team_efficiency",
                   project_id: str | None = None) -> dict:
    product = get_product(conn, product_id)
    profile = get_profile(conn, profile_id)
    corpus = build_corpus(conn, project_id)
    dims = corpus["dims"]
    pcontrib = corpus["contrib"].get(product_id, {})
    items = []
    for tid, dmap in pcontrib.items():
        for did, scores in dmap.items():
            items.append({"task_id": tid, "level": corpus["tasks"].get(tid, {}).get("level", "L2"),
                          "dimension_id": did, "score_100": sum(scores) / len(scores)})
    dim_agg = scoring.aggregate_dimension_scores(items, {"L1": 1, "L2": 1.5, "L3": 2, "L4": 2.5})
    dim_scores = {did: (dim_agg[did]["score_100"] if did in dim_agg else None)
                  for did in profile["weights"]}
    wt = scoring.weighted_total(dim_scores, profile["weights"])

    # 任务级结果（按任务聚合运行）
    runs = [r for r in corpus["runs"] if r["product_id"] == product_id]
    task_rows = []
    for tid in sorted({r["task_id"] for r in runs} | set(pcontrib.keys())):
        trs = [r for r in runs if r["task_id"] == tid]
        if not trs:
            continue
        avg_score = round(sum(r["task_score"] or 0 for r in trs) / len(trs), 1)
        all_pass = all(r["passed"] for r in trs)
        any_partial = any(r["partial"] for r in trs)
        max_ev = max((r.get("evidence_level") for r in trs),
                      key=lambda x: config.EVIDENCE_ORDER.get(x or "E0", 0))
        task_rows.append({
            "task_id": tid, "title": corpus["tasks"][tid]["title"] if tid in corpus["tasks"] else tid,
            "level": corpus["tasks"][tid].get("level") if tid in corpus["tasks"] else None,
            "runs": len(trs), "avg_task_score": avg_score,
            "status": "pass" if all_pass else ("partial" if any_partial else "fail"),
            "evidence_level": max_ev,
            "run_ids": [r["id"] for r in trs],
        })

    evidence = conn.execute(
        """SELECT e.* FROM evidence e JOIN runs r ON e.run_id=r.id
           WHERE r.product_id=? ORDER BY e.uploaded_at DESC LIMIT 200""", (product_id,)).fetchall()
    events = conn.execute(
        "SELECT * FROM security_events WHERE product_id=? ORDER BY created_at DESC",
        (product_id,)).fetchall()
    pk = scoring.pass_k({k: v for k, v in corpus["groups"].items() if k[0] == product_id})
    passing = sum(1 for r in runs if r["passed"])
    cpst = scoring.cpst(corpus["costs"].get(product_id, []), passing, config.DEFAULT_HOURLY_RATE_CNY)

    return {
        "product": product, "profile": profile, "weighting": wt,
        "dimensions": [
            {"id": did, "name": dims[did]["name"], "axis": dims[did]["axis"],
             "min_evidence": dims[did]["min_evidence"], "veto": bool(dims[did]["veto"]),
             "score_100": dim_agg[did]["score_100"] if did in dim_agg else None,
             "task_count": dim_agg[did]["task_count"] if did in dim_agg else 0,
             "weight": profile["weights"].get(did, 0),
             "zero_weight": profile["weights"].get(did, 0) == 0,
             "anchors": dims[did]["anchors"]}
            for did in profile["weights"]
        ],
        "tasks": task_rows,
        "evidence": [dict(e) for e in evidence],
        "security_events": [dict(e) for e in events],
        "pass_k": pk, "cpst": cpst,
        "audit": list_audit(conn, limit=100),
    }


def report_data(conn, project_id: str) -> dict:
    project = get_project(conn, project_id)
    lb = leaderboard(conn, project["weight_profile_id"], project_id=project_id)
    # 项目级 CPST 汇总
    runs = list_runs(conn, project_id=project_id, status="finalized")
    cost_rows = []
    for r in runs:
        c = get_cost(conn, r["id"])
        if c:
            cost_rows.append(c)
    passing = sum(1 for r in runs if r["passed"])
    cpst = scoring.cpst(cost_rows, passing, project["hourly_rate"])
    events = [dict(r) for r in conn.execute(
        "SELECT * FROM security_events WHERE project_id=? ORDER BY created_at", (project_id,)).fetchall()]
    audit_timeline = list_audit(conn, limit=500)
    tasks = get_tasks(conn)
    # 每个参评产品的任务级结果（供报告第三章）
    task_details = []
    for prow in lb["rows"]:
        pd = product_detail(conn, prow["product_id"], project["weight_profile_id"], project_id)
        task_details.append({"product_id": prow["product_id"], "name": prow["name"],
                             "vendor": prow["vendor"], "tasks": pd["tasks"]})
    return {
        "project": project, "leaderboard": lb, "cpst": cpst,
        "security_events": events, "audit": audit_timeline,
        "task_details": task_details,
        "task_count": len(tasks), "generated_at": now_iso(),
        "disclaimer": "本报告由 EvalBench MVP 基于受控证据与双人盲评生成；NA 表示证据不足，不等于 0 分。",
    }
