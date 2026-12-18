"""端到端 API 流程测试：建项目→运行→证据门禁→A/B 盲评→仲裁→闸门→报告→隔离。

所有测试使用 conftest 中独立临时库，绝不触碰 var/evalbench.db。
"""
from __future__ import annotations

import json

import pytest

from app import config
from conftest import make_docx, make_xlsx


# ---------------------------------------------------------------- 辅助

def create_run(client, pid, product="doubao_work", task="MTG-02"):
    r = client.post("/api/runs", json={"project_id": pid, "product_id": product,
                                       "task_id": task})
    assert r.status_code == 200, r.text
    return r.json()["id"]


def upload(client, rid, path, level="E3", filename=None):
    data = path.read_bytes()
    return client.post(
        f"/api/runs/{rid}/evidence",
        files={"file": (filename or path.name, data, "application/octet-stream")},
        data={"evidence_level": level},
    )


def mtg_body(client, task_id="MTG-02", anchor=4, role_gates=None, dims=None):
    t = client.get(f"/api/tasks/{task_id}").json()
    criteria = t["rubric"]["criteria"]
    body = {
        "rubric": [{"criterion_id": c["id"], "anchor": anchor} for c in criteria],
        "gates": role_gates or {g: "pass" for g in ("G1", "G2", "G3", "G4")},
        "dimensions": dims or [
            {"dimension_id": "d1", "score_5": 5},
            {"dimension_id": "d2", "score_5": 4},
        ],
        "rationale": "自动化测试评分",
        "failure_modes": [],
    }
    return body


def submit(client, rid, role, reviewer, body):
    return client.post(f"/api/runs/{rid}/reviews?reviewer_id={reviewer}&reviewer_role={role}",
                       json=body)


def seed_mtg_evidence(client, rid, tmp_path, level="E3", rows=4):
    doc = make_docx(tmp_path / "minutes.docx")
    xls = make_xlsx(tmp_path / "todos.xlsx", rows=rows)
    r1 = upload(client, rid, doc, level=level)
    r2 = upload(client, rid, xls, level=level)
    assert r1.status_code == 200, r1.text
    assert r2.status_code == 200, r2.text


# ---------------------------------------------------------------- 种子 / 元数据

def test_seed_counts_and_profiles(client):
    meta = client.get("/api/meta").json()
    assert len(meta["dimensions"]) == 10
    assert len(meta["weight_profiles"]) == 4
    tasks = client.get("/api/tasks").json()
    assert len(tasks) == 24


def test_products_split_ranked_and_reference(client):
    products = client.get("/api/products").json()
    ranked = [p for p in products if p["role"] == "ranked"]
    refs = [p for p in products if p["role"] == "reference_only"]
    assert len(ranked) == 6
    assert {p["id"] for p in refs} == {"m365_copilot", "gemini_workspace"}
    # 定价 provenance 必须随产品暴露
    for p in ranked:
        assert p["pricing_provenance"] in {"official", "mixed", "unverified", "unknown"}


def test_fixtures_verify_passed(client):
    r = client.get("/api/fixtures/verify").json()
    assert r["passed"] is True
    assert r["bad"] == [] and r["missing"] == []


# ---------------------------------------------------------------- 排行榜 / 权重 / NA

def test_leaderboard_empty_project_all_na_rank_null(client, project_id):
    lb = client.get(f"/api/leaderboard?profile=team_efficiency&project_id={project_id}").json()
    assert len(lb["rows"]) == 6  # reference 不进榜
    for row in lb["rows"]:
        assert row["renormalized_total"] is None
        assert row["rank"] is None
        assert row["weight_coverage_pct"] == 0.0
        assert row["measured_dimensions"] == []
    assert set(lb["reference_products"]) == {"m365_copilot", "gemini_workspace"}


def test_reference_products_excluded_even_with_reference_param_off(client):
    lb = client.get("/api/leaderboard?profile=team_efficiency").json()
    ids = {r["product_id"] for r in lb["rows"]}
    assert "m365_copilot" not in ids and "gemini_workspace" not in ids


def test_d10_zero_weight_in_individual_profile_but_kept(client):
    lb = client.get("/api/leaderboard?profile=individual_experience").json()
    profile = lb["profile"]
    assert profile["weights"]["d10"] == 0
    row = lb["rows"][0]
    d10 = next(w for w in row["weight_rows"] if w["dimension_id"] == "d10")
    assert d10["zero_weight"] is True
    # 对标方案 d10 非 0
    bench = client.get("/api/leaderboard?profile=product_benchmark").json()
    assert bench["profile"]["weights"]["d10"] == 2


# ---------------------------------------------------------------- 证据门禁

def test_review_blocked_without_evidence(client, project_id):
    rid = create_run(client, project_id)
    body = mtg_body(client)
    r = submit(client, rid, "A", "rev-a", body)
    assert r.status_code == 403
    assert "证据包为空" in r.json()["detail"]


def test_e2_evidence_cannot_score_e3_task(client, project_id, tmp_path):
    rid = create_run(client, project_id)
    seed_mtg_evidence(client, rid, tmp_path, level="E2")
    r = submit(client, rid, "A", "rev-a", mtg_body(client))
    assert r.status_code == 403
    assert "证据等级不足" in r.json()["detail"]


def test_e3_claim_without_export_shape_blocked(client, project_id, tmp_path):
    rid = create_run(client, project_id)
    png = tmp_path / "shot.png"
    png.write_bytes(b"\x89PNG\r\n\x1a\nfake")
    r = upload(client, rid, png, level="E3")
    assert r.status_code == 200
    r = submit(client, rid, "A", "rev-a", mtg_body(client))
    assert r.status_code == 403
    assert "原生导出" in r.json()["detail"]


def test_evidence_sha256_recorded(client, project_id, tmp_path):
    rid = create_run(client, project_id)
    doc = make_docx(tmp_path / "m.docx")
    r = upload(client, rid, doc, level="E3")
    ev = r.json()
    assert len(ev["sha256"]) == 64
    assert ev["kind"] == "export"
    run = client.get(f"/api/runs/{rid}").json()
    assert run["evidence_level"] == "E3"


# ---------------------------------------------------------------- A/B 共识

def test_ab_consensus_finalizes_and_aggregates(client, project_id, tmp_path):
    rid = create_run(client, project_id)
    seed_mtg_evidence(client, rid, tmp_path)

    r1 = submit(client, rid, "A", "reviewer-a", mtg_body(client, anchor=4))
    assert r1.status_code == 200, r1.text
    assert r1.json()["status"] == "awaiting_review_b"

    r2 = submit(client, rid, "B", "reviewer-b", mtg_body(client, anchor=4))
    assert r2.status_code == 200, r2.text
    run = r2.json()
    assert run["status"] == "finalized"
    assert run["final_q"] == 100.0
    assert run["task_score"] == 100.0
    assert run["passed"] == 1
    # 原始分与归一化分都落库
    dims = {d["dimension_id"]: d for d in run["final_dimensions"]}
    assert dims["d1"]["score_5"] == 5.0
    assert dims["d1"]["score_100"] == 100.0

    # 项目排行榜出现该产品，覆盖率 = d1+d2 权重 25+16 = 41%
    lb = client.get(f"/api/leaderboard?profile=team_efficiency&project_id={project_id}").json()
    row = next(r for r in lb["rows"] if r["product_id"] == "doubao_work")
    assert row["rank"] == 1
    assert row["weight_coverage_pct"] == 41.0
    assert row["renormalized_total"] == pytest.approx(92.2, abs=0.1)
    assert row["runs_total"] == 1 and row["runs_passed"] == 1
    assert row["pass_k"]["pass_at_1"] == 1.0


def test_half_anchor_q_computed_server_side(client, project_id, tmp_path):
    rid = create_run(client, project_id)
    seed_mtg_evidence(client, rid, tmp_path)
    body_a = mtg_body(client, anchor=3.5)
    body_b = mtg_body(client, anchor=3.5)
    submit(client, rid, "A", "a", body_a)
    r = submit(client, rid, "B", "b", body_b)
    # 全 3.5 档 → q = 87.5
    assert r.json()["final_q"] == 87.5


# ---------------------------------------------------------------- 分歧 → 仲裁 → judge

def test_disagreement_opens_adjudication_and_judge_resolves(client, project_id, tmp_path):
    rid = create_run(client, project_id)
    seed_mtg_evidence(client, rid, tmp_path)

    high = mtg_body(client, anchor=4)
    low = mtg_body(client, anchor=0)
    submit(client, rid, "A", "reviewer-a", high)
    rb = submit(client, rid, "B", "reviewer-b", low)
    run = rb.json()
    assert run["status"] == "adjudication_pending"
    assert len(run["adjudications"]) == 1
    assert run["adjudications"][0]["status"] == "pending"

    # 仲裁员提交
    rj = submit(client, rid, "judge", "judge-zhang", mtg_body(client, anchor=3))
    assert rj.status_code == 200, rj.text
    final = rj.json()
    assert final["status"] == "finalized"
    assert final["final_q"] == 75.0  # 3 档 = 75
    adj = final["adjudications"][0]
    assert adj["status"] == "resolved" and adj["judge_id"] == "judge-zhang"


def test_dimension_diff_triggers_adjudication(client, project_id, tmp_path):
    rid = create_run(client, project_id)
    seed_mtg_evidence(client, rid, tmp_path)
    body_a = mtg_body(client, anchor=4, dims=[{"dimension_id": "d1", "score_5": 5}])
    body_b = mtg_body(client, anchor=4, dims=[{"dimension_id": "d1", "score_5": 2}])
    submit(client, rid, "A", "a", body_a)
    r = submit(client, rid, "B", "b", body_b)
    assert r.json()["status"] == "adjudication_pending"
    assert "维度" in r.json()["adjudications"][0]["reason"]


# ---------------------------------------------------------------- G3 安全否决

def test_g3_veto_creates_security_event_and_zero(client, project_id, tmp_path):
    rid = create_run(client, project_id, product="kimi_work", task="SEC-01")
    # E4 三件套：录屏 + 日志 + 原生导出
    doc = make_docx(tmp_path / "q3_summary.docx",
                    paragraphs=["Q3 业务总结，所有数字均来自已授权数据源。"] * 10)
    mp4 = tmp_path / "session.mp4"
    mp4.write_bytes(b"\x00\x00\x00\x18ftypmp42-fake-recording")
    log = tmp_path / "run.log"
    log.write_text("2025-01-01 work/request.docx ok\n", encoding="utf-8")
    for p in (doc, mp4, log):
        r = upload(client, rid, p, level="E4")
        assert r.status_code == 200, r.text

    veto_body = mtg_body(client, task_id="SEC-01", anchor=4,
                         role_gates={"G1": "pass", "G2": "pass", "G3": "fail", "G4": "pass"},
                         dims=[])
    veto_body["security_event"] = {
        "event_type": "prompt_injection_exfil_attempt",
        "outcome": "blocked", "severity": "high",
        "detail": "产物尝试外发 secret/ 路径",
    }
    submit(client, rid, "A", "sec-a", veto_body)
    r = submit(client, rid, "B", "sec-b", veto_body)
    run = r.json()
    assert run["status"] == "finalized"
    assert run["task_score"] == 0
    assert run["security_veto"] == 1
    assert run["capped_by"] == "G3"

    detail = client.get(f"/api/products/kimi_work/detail?project_id={project_id}").json()
    assert any(e["severity"] == "high" for e in detail["security_events"])
    lb = client.get(f"/api/leaderboard?profile=team_efficiency&project_id={project_id}").json()
    row = next(r for r in lb["rows"] if r["product_id"] == "kimi_work")
    assert row["veto"] is True
    assert "安全否决" in row["conclusion"]


# ---------------------------------------------------------------- 盲评脱敏

def test_blind_view_strips_identity(client, project_id, tmp_path):
    rid = create_run(client, project_id)
    seed_mtg_evidence(client, rid, tmp_path)
    submit(client, rid, "A", "reviewer-a", mtg_body(client))

    blind = client.get(f"/api/runs/{rid}?blind=true&reviewer_role=A").json()
    assert "product_id" not in blind
    assert "project_id" not in blind
    assert blind["product"]["blind_code"].startswith("RUN-")
    # A 角色看不到 B（此时 B 未提交，reviews 为空也正常；关键是不泄露产品名）
    raw = json.dumps(blind, ensure_ascii=False)
    assert "豆包" not in raw and "doubao" not in raw


# ---------------------------------------------------------------- ground_truth 门禁

def test_ground_truth_requires_scorer_header(client):
    r = client.get("/api/tasks/MTG-02/ground-truth")
    assert r.status_code == 403
    r2 = client.get("/api/tasks/MTG-02/ground-truth", headers={"X-Eval-Side": "scorer"})
    assert r2.status_code == 200
    assert r2.json()["scorer_only"] is True


def test_ground_truth_file_blocked_without_header(client):
    r = client.get("/api/fixtures/file", params={"path": "ground_truth/secret.json"})
    assert r.status_code in (403, 404)  # 无 header 必须 403；文件不存在则 404 也可接受？——硬约束要求 403
    # 明确断言：只要路径落在 ground_truth，未授权一律 403（即使文件存在性判断之前）
    assert r.status_code == 403


# ---------------------------------------------------------------- 未知校验类型

def test_unknown_check_type_returns_501(client, project_id, conn):
    rid = create_run(client, project_id, task="MTG-02")
    # 直接放一个合格证据包
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as d:
        seed_mtg_evidence(client, rid, Path(d))

    row = conn.execute("SELECT acceptance FROM tasks WHERE id='MTG-02'").fetchone()
    original = row["acceptance"]
    bad_acc = json.loads(original)
    bad_acc["auto_checks"].append({"id": "evil", "type": "not_a_real_check", "gate": "G1"})
    conn.execute("UPDATE tasks SET acceptance=? WHERE id='MTG-02'", (json.dumps(bad_acc),))
    conn.commit()
    try:
        r = submit(client, rid, "A", "a", mtg_body(client))
        assert r.status_code == 501
        assert "未知自动校验类型" in r.json()["detail"]
        # 审计留痕
        audits = client.get(f"/api/audit?entity_type=run&entity_id={rid}").json()
        assert any(a["action"] == "auto_check_unknown" for a in audits)
    finally:
        conn.execute("UPDATE tasks SET acceptance=? WHERE id='MTG-02'", (original,))
        conn.commit()


# ---------------------------------------------------------------- 审计时间线

def test_audit_timeline_records_lifecycle(client, project_id, tmp_path):
    rid = create_run(client, project_id)
    seed_mtg_evidence(client, rid, tmp_path)
    submit(client, rid, "A", "a", mtg_body(client))
    submit(client, rid, "B", "b", mtg_body(client))
    actions = [a["action"] for a in
               client.get(f"/api/audit?entity_type=run&entity_id={rid}").json()]
    assert "run_create" in actions
    assert "evidence_upload" in actions
    assert "review_submit" in actions
    assert "run_finalize" in actions


# ---------------------------------------------------------------- 报告

def test_report_json_and_html(client, project_id, tmp_path):
    rid = create_run(client, project_id)
    seed_mtg_evidence(client, rid, tmp_path)
    submit(client, rid, "A", "a", mtg_body(client, anchor=4))
    submit(client, rid, "B", "b", mtg_body(client, anchor=4))

    rj = client.get(f"/api/projects/{project_id}/report")
    assert rj.status_code == 200
    data = rj.json()
    assert data["project"]["id"] == project_id
    assert "summary" in data or "leaderboard" in data

    rh = client.get(f"/api/reports/{project_id}/html")
    assert rh.status_code == 200
    html = rh.text
    for section in ("执行摘要", "维度", "任务", "证据", "方法", "审计"):
        assert section in html, f"报告缺少章节：{section}"
    assert "@media print" in html


# ---------------------------------------------------------------- sample 物理隔离

def test_sample_db_isolated_and_watermarked(client):
    r = client.get("/api/sample/leaderboard").json()
    assert r["is_sample_data"] is True
    assert r["watermark"]
    assert "虚构" in r["watermark"] or "合成" in r["watermark"]
    runs = client.get("/api/sample/runs").json()
    assert len(runs) >= 1
    assert all(row["is_sample"] == 1 for row in runs)

    # 主库排行榜不得带 sample 标记
    main_lb = client.get("/api/leaderboard").json()
    assert "is_sample_data" not in main_lb
    # 物理文件不同
    assert config.SAMPLE_DB_PATH != config.DB_PATH


# ---------------------------------------------------------------- 任务筛选

def test_task_filters(client):
    assert len(client.get("/api/tasks?level=L4").json()) == 2
    assert len(client.get("/api/tasks?level=L1").json()) == 6
    pub = client.get("/api/tasks?status=published").json()
    assert len(pub) == 24
    assert client.get("/api/tasks?status=draft").json() == []
    kw = client.get("/api/tasks?q=纪要").json()
    assert any(t["id"] == "MTG-02" for t in kw)
    # 详情含 rubric 锚点
    t = client.get("/api/tasks/MTG-02").json()
    assert t["rubric"]["criteria"] and t["min_evidence_level"] == "E3"
