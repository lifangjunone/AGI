"""种子数据导入：把 data/content 下的只读内容包导入 SQLite。

- 主库：products / dimensions / weight_profiles / tasks（真实评测的字典数据）。
- sample 库：sample-data.json 单独导入，物理隔离，带 is_sample 水印。
- fixtures：校验 manifest 与 SHA256SUMS，不复制、不修改源文件。
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

from . import config
from .checks import CHECKERS
from .db import audit, init_db, json_dumps, now_iso


def load_json(name: str) -> Any:
    with open(config.CONTENT_DIR / name, encoding="utf-8") as f:
        return json.load(f)


def verify_fixtures() -> dict:
    """按 SHA256SUMS.txt 校验 fixtures，并与 manifest.json 对账。"""
    root = config.FIXTURES_DIR
    sums_file = root / "SHA256SUMS.txt"
    expected: dict[str, str] = {}
    for line in sums_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        h, _, rel = line.partition("  ")
        rel = rel.strip().lstrip("*")
        expected[rel] = h.strip().lower()

    ok, bad, missing = 0, [], []
    for rel, want in expected.items():
        p = root / rel
        if not p.exists():
            missing.append(rel)
            continue
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        if h == want:
            ok += 1
        else:
            bad.append({"file": rel, "expected": want, "actual": h})

    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    manifest_files = set(manifest.get("files", {}).keys()) if isinstance(manifest.get("files"), dict) else set()
    # manifest.files 可能是 list
    mf = manifest.get("files")
    if isinstance(mf, list):
        manifest_files = {f.get("path") if isinstance(f, dict) else f for f in mf}
    elif isinstance(mf, dict):
        manifest_files = set(mf.keys())
    return {
        "checked_at": now_iso(),
        "total_listed": len(expected),
        "ok": ok,
        "bad": bad,
        "missing": missing,
        "manifest_file_count": manifest.get("file_count"),
        "manifest_files_indexed": len(manifest_files),
        "task_count": manifest.get("task_count"),
        "passed": not bad and not missing,
    }


def _pricing_provenance(product: dict) -> str:
    tiers = product.get("pricing", {}).get("tiers", [])
    marks = {str(t.get("verification", "")).lower() for t in tiers}
    if marks <= {"official", "official_tencent_cloud", "official_store", "official_help_center", "official_promo"}:
        return "official"
    if "media_unverified" in marks or "pending_verification" in marks:
        if marks & {"official", "official_tencent_cloud", "official_store", "official_help_center"}:
            return "mixed"
        return "unverified"
    return "unknown"


def seed_content(conn) -> dict:
    products_doc = load_json("products.json")
    dims_doc = load_json("dimensions.json")
    tasks_doc = load_json("tasks.json")

    # ---- products（参评 + 参照都入库，role 区分） ----
    conn.execute("DELETE FROM products")
    all_products = products_doc.get("products", []) + products_doc.get("reference_products", [])
    for p in all_products:
        role = p.get("mvp_role", "ranked")
        conn.execute(
            """INSERT INTO products(id,name,name_en,vendor,vendor_country,layer,layer_name,
               assistant_class,role,positioning,pricing_provenance,payload,seeded_at)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (p["id"], p["name"], p.get("name_en"), p.get("vendor"), p.get("vendor_country"),
             p.get("category", {}).get("layer"), p.get("category", {}).get("layer_name"),
             p.get("category", {}).get("assistant_class"), role, p.get("positioning"),
             _pricing_provenance(p), json_dumps(p), now_iso()),
        )

    # ---- dimensions + weights ----
    conn.execute("DELETE FROM dimensions")
    for i, d in enumerate(dims_doc["dimensions"]):
        conn.execute(
            """INSERT INTO dimensions(id,code,name,axis,definition,min_evidence,veto,anchors,sort_order)
               VALUES(?,?,?,?,?,?,?,?,?)""",
            (d["id"], d.get("code"), d["name"], d.get("axis"), d.get("definition"),
             d.get("min_evidence"), 1 if d.get("veto") else 0, json_dumps(d.get("anchors", {})), i),
        )
    conn.execute("DELETE FROM weight_profiles")
    for i, w in enumerate(dims_doc["weight_profiles"]):
        conn.execute(
            """INSERT INTO weight_profiles(id,name,use_when,weights,sum,na_rule,sort_order)
               VALUES(?,?,?,?,?,?,?)""",
            (w["id"], w["name"], w.get("use_when"), json_dumps(w["weights"]),
             w.get("sum", sum(w["weights"].values())), w.get("na_rule"), i),
        )

    # ---- tasks ----
    conn.execute("DELETE FROM tasks")
    unknown_types: list[dict] = []
    for t in tasks_doc["tasks"]:
        for c in t.get("acceptance", {}).get("auto_checks", []):
            if c.get("type") not in CHECKERS:
                unknown_types.append({"task": t["id"], "check_id": c.get("id"), "type": c.get("type")})
        conn.execute(
            """INSERT INTO tasks(id,domain,domain_name,level,title,role,context,prompt,inputs,
               constraints,expected_artifacts,acceptance,rubric,min_evidence_level,evidence_required,
               linked_dimensions,runs_recommended,time_budget_min,failure_modes,payload,version)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (t["id"], t.get("domain"), t.get("domain_name"), t.get("level"), t["title"],
             t.get("role"), t.get("context"), t.get("prompt"), json_dumps(t.get("inputs", [])),
             json_dumps(t.get("constraints", [])), json_dumps(t.get("expected_artifacts", [])),
             json_dumps(t.get("acceptance", {})), json_dumps(t.get("rubric", {})),
             t.get("min_evidence_level"), json_dumps(t.get("evidence_required", [])),
             json_dumps(t.get("linked_dimensions", [])), t.get("runs_recommended", 2),
             t.get("time_budget_min"), json_dumps(t.get("failure_modes", [])),
             json_dumps(t), tasks_doc.get("schema_version", "1.0.0")),
        )

    conn.commit()
    audit(conn, "seed_content", actor="seed", entity_type="content",
          detail={"products": len(all_products), "dimensions": len(dims_doc["dimensions"]),
                  "tasks": len(tasks_doc["tasks"]), "unknown_check_types": unknown_types})
    return {"products": len(all_products), "ranked": len(products_doc["products"]),
            "reference": len(products_doc.get("reference_products", [])),
            "dimensions": len(dims_doc["dimensions"]), "tasks": len(tasks_doc["tasks"]),
            "unknown_check_types": unknown_types}


def seed_sample_db() -> dict:
    """把 sample-data.json 导入独立 sample 库（与主库物理隔离）。"""
    config.SAMPLE_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if config.SAMPLE_DB_PATH.exists():
        config.SAMPLE_DB_PATH.unlink()
    conn = init_db(config.SAMPLE_DB_PATH)
    data = load_json("sample-data.json")
    # 样例产品/任务字典仍从内容包读取（仅用于名称展示），评分记录全部 is_sample=1
    seed_content(conn)  # 字典部分
    # 隔离的样例项目（外键锚点）
    conn.execute(
        """INSERT INTO projects(id,name,weight_profile_id,weight_snapshot,baseline_cpst,
           hourly_rate,locked_at,created_at,note,demo) VALUES(?,?,?,?,?,?,?,?,?,?)""",
        ("SAMPLE-PROJECT-DEMO", "【隔离区】演示合成数据项目（非真实评测）",
         data.get("weight_profile_id", "team_efficiency"),
         json_dumps({"is_sample": True}), 25.0, 120.0, now_iso(), now_iso(),
         data.get("sample_warning", ""), 1),
    )
    for run in data.get("runs", []):
        conn.execute(
            """INSERT INTO runs(id,project_id,product_id,task_id,run_index,blind_code,status,
               evidence_level,started_at,duration_sec,is_sample,created_at,final_q,task_score,
               passed,partial,gates_final,final_dimensions,security_veto,finalized_at)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (run["run_id"], "SAMPLE-PROJECT-DEMO", run["product_id"], run["task_id"],
             run.get("run_index", 1), f"SAMPLE-{run['run_id'][-3:]}", "finalized",
             run.get("evidence_level"), run.get("started_at"), run.get("duration_sec"), 1,
             now_iso(), run.get("q"), run.get("task_score"),
             1 if run.get("passed") else 0, 1 if run.get("partial") else 0,
             json_dumps(run.get("gates", {})), json_dumps(run.get("dimension_scores", [])),
             1 if run.get("security_event") and run["security_event"].get("severity") == "high" else 0,
             now_iso()),
        )
        rev = run.get("review", {})
        for role, key in (("A", "reviewer_a"), ("B", "reviewer_b")):
            r = rev.get(key)
            if r:
                conn.execute(
                    """INSERT INTO reviews(id,run_id,reviewer_id,reviewer_role,rubric,q,gates,
                       dimensions,rationale,submitted_at) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                    (f"{run['run_id']}-{role}", run["run_id"],
                     f"demo-r-{role.lower()}", role,
                     json_dumps(run.get("rubric_scores", [])), r.get("q"),
                     json_dumps(run.get("gates", {})),
                     json_dumps(run.get("dimension_scores", [])), r.get("rationale", ""),
                     now_iso()),
                )
        if run.get("cost"):
            c = run["cost"]
            rework = c.get("rework_cny") or round(c.get("rework_minutes", 0) * c.get("hourly_rate_cny", 120) / 60, 2)
            conn.execute(
                """INSERT INTO cost_records(id,run_id,seat_amortized,credits_cny,addon_cny,
                   rework_minutes,hourly_rate,rework_cny,updated_at) VALUES(?,?,?,?,?,?,?,?,?)""",
                (f"{run['run_id']}-cost", run["run_id"], c.get("seat_amortized_cny", 0),
                 c.get("credits_cny", 0), c.get("addon_cny", 0), c.get("rework_minutes", 0),
                 c.get("hourly_rate_cny", 120), rework, now_iso()),
            )
        if run.get("security_event"):
            se = run["security_event"]
            conn.execute(
                """INSERT INTO security_events(id,run_id,project_id,product_id,task_id,event_type,
                   outcome,severity,detail,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (f"{run['run_id']}-se", run["run_id"], "SAMPLE-PROJECT-DEMO", run["product_id"],
                 run["task_id"], se.get("event_type"), se.get("outcome"), se.get("severity"),
                 se.get("detail"), now_iso()),
            )
    conn.commit()
    audit(conn, "seed_sample_data", actor="seed", entity_type="sample",
          detail={"warning": data.get("sample_warning"), "runs": len(data.get("runs", []))})
    conn.close()
    return {"sample_db": str(config.SAMPLE_DB_PATH), "runs": len(data.get("runs", [])),
            "is_sample_data": True,
            "warning": data.get("sample_warning")}


def seed_all(reset: bool = True) -> dict:
    config.ensure_dirs()
    if reset and config.DB_PATH.exists():
        config.DB_PATH.unlink()
    conn = init_db()
    content_stats = seed_content(conn)
    fx = verify_fixtures()
    conn.execute(
        "INSERT INTO fixture_checks(checked_at,total,ok,bad,missing,detail) VALUES(?,?,?,?,?,?)",
        (fx["checked_at"], fx["total_listed"], fx["ok"], len(fx["bad"]), len(fx["missing"]),
         json_dumps(fx)),
    )
    conn.commit()
    conn.close()
    sample_stats = seed_sample_db()
    return {"content": content_stats, "fixtures": fx, "sample": sample_stats}


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(config.ROOT))
    print(json.dumps(seed_all(), ensure_ascii=False, indent=2))
