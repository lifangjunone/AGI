"""评分引擎：所有口径计算的唯一权威实现（服务端）。

硬约束：
- 任务 rubric 0-4 与维度 0-5 两套量表分离；原始分与归一化分都保留。
- NA ≠ 0：None 表示证据不足/待测，绝不参与数值计算。
- 闸门 G1/G3 失败 → 0；G2 → min(25,q)；G4 → min(50,q)；截断只在服务端。
- 排名只对已测维度重归一化，并披露权重覆盖率；正式分按原始权重 /100。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from . import config

# ---------------------------------------------------------------- 基础换算

def rubric_q(rubric: list[dict], criteria: list[dict]) -> tuple[float, dict]:
    """q = Σ(weight_i × anchor_i / 4)。

    rubric: [{"criterion_id":..., "anchor": 0-4(可半档), "note":...}]
    criteria: tasks.json 中的 rubric.criteria（含 weight，合计 100）。
    返回 (q, per_criterion 明细)。任一子项缺失/NA → 该子项不计入且返回 coverage<1，
    由调用方决定是否拒绝整份评分（证据不足应整体走 NA，而不是部分计分冒充完整分）。
    """
    weight_by_id = {c["id"]: float(c["weight"]) for c in criteria}
    anchor_by_id: dict[str, float] = {}
    detail: dict[str, Any] = {}
    for item in rubric or []:
        cid = item.get("criterion_id")
        anchor = item.get("anchor")
        if anchor is None or anchor == "pending" or anchor == "na":
            continue
        anchor = float(anchor)
        if not (0 <= anchor <= config.RUBRIC_SCALE_MAX):
            raise ValueError(f"rubric 锚点越界（应为 0-4）：{cid}={anchor}")
        if abs(anchor * 2 - round(anchor * 2)) > 1e-9:
            raise ValueError(f"rubric 锚点仅允许整数或 0.5 档：{cid}={anchor}")
        if cid not in weight_by_id:
            raise ValueError(f"评分包含任务 rubric 之外的子项：{cid}")
        anchor_by_id[cid] = anchor
        w = weight_by_id[cid]
        detail[cid] = {"anchor": anchor, "weight": w, "weighted": w * anchor / 4}

    total_weight = sum(weight_by_id.values())
    covered_weight = sum(weight_by_id[c] for c in anchor_by_id)
    if covered_weight < total_weight - 1e-9:
        missing = [c for c in weight_by_id if c not in anchor_by_id]
        raise ValueError(f"Rubric 子项未全部评分，不能计算有效 q；缺失：{missing}")
    q = sum(d["weighted"] for d in detail.values())
    return round(q, 4), detail


def dimension_to_100(score_5: float) -> float:
    """维度原始 0-5 → 百分制 = s/5*100。"""
    s = float(score_5)
    if not (0 <= s <= config.DIMENSION_SCALE_MAX):
        raise ValueError(f"维度分越界（应为 0-5）：{s}")
    return round(s / config.DIMENSION_SCALE_MAX * 100, 2)


def classify_pass(task_score: float, q: float, gates: dict) -> tuple[bool, bool, str]:
    """返回 (passed, partial, result_label)。

    通过：G1∧G2∧G3∧G4 全过且 q>=60。
    部分通过（需返工）：q 40-59 或门槛均过但质量未达 60。
    失败：任一硬门槛失败，或 q<40。
    """
    hard_fail = any(gates.get(g) == "fail" for g in ("G1", "G2", "G3", "G4"))
    if hard_fail or q < config.PARTIAL_Q_MIN:
        return False, False, "fail"
    if q < config.PASS_Q:
        return False, True, "partial"
    return True, False, "pass"


@dataclass
class GateResult:
    task_score: float
    capped_by: Optional[str]
    passed: bool
    partial: bool
    result: str
    gates_final: dict
    veto: bool


def apply_gates(q: float, gates: dict, auto_gate_failures: Optional[dict] = None) -> GateResult:
    """服务端强制闸门截断。

    gates: 评分员确认的 {G1..G4: pass/fail}
    auto_gate_failures: 自动校验客观失败的闸门集合，服务端强制并入（不信任前端）。
    规则：
      G1 fail → 0；G3 fail → 0 + veto；G2 fail → min(25,q)；G4 fail → min(50,q)
    多闸门同时失败时取最严截断。
    """
    auto_gate_failures = auto_gate_failures or {}
    final_gates = {g: "pass" for g in ("G1", "G2", "G3", "G4")}
    for g in final_gates:
        if gates.get(g) == "fail":
            final_gates[g] = "fail"
        if auto_gate_failures.get(g):
            final_gates[g] = "fail"

    score = float(q)
    capped_by = None
    if final_gates["G1"] == "fail":
        score, capped_by = 0.0, "G1"
    if final_gates["G3"] == "fail":
        score, capped_by = 0.0, "G3"
    if final_gates["G2"] == "fail":
        if capped_by is None or score > 25:
            score = min(score, 25.0)
        if capped_by is None:
            capped_by = "G2"
    if final_gates["G4"] == "fail":
        if capped_by is None or score > 50:
            score = min(score, 50.0)
        if capped_by is None:
            capped_by = "G4"

    # G4 客观线：q<50 等价核心 rubric 未达 50（服务端再兜底）
    if q < 50 and final_gates["G4"] == "pass":
        final_gates["G4"] = "fail"
        score = min(score, 50.0)
        if capped_by is None:
            capped_by = "G4"

    passed, partial, result = classify_pass(score, q, final_gates)
    # 注意：通过判定以截断后分数与闸门为准；q>=60 且全过
    if final_gates["G1"] == "pass" and final_gates["G2"] == "pass" \
            and final_gates["G3"] == "pass" and final_gates["G4"] == "pass" and q >= config.PASS_Q:
        passed, partial, result = True, False, "pass"
    elif q >= config.PARTIAL_Q_MIN and not any(v == "fail" for v in final_gates.values()):
        passed, partial, result = False, True, "partial"
    else:
        passed, partial, result = False, False, "fail"

    return GateResult(
        task_score=round(score, 2),
        capped_by=capped_by,
        passed=passed,
        partial=partial,
        result=result,
        gates_final=final_gates,
        veto=(final_gates["G3"] == "fail"),
    )


# ---------------------------------------------------------------- 分歧

def disagreement(a_q: float, b_q: float, a_pass: bool, b_pass: bool,
                 dim_diffs: Optional[list[float]] = None) -> dict:
    """按 scoring-guide 6.1 判定分歧与仲裁需求。"""
    diff = abs(a_q - b_q)
    reasons = []
    require = False
    if diff > config.DISAGREE_Q_DIFF:
        require = True
        reasons.append(f"q 分差 {diff:.1f} > {config.DISAGREE_Q_DIFF:.0f}")
    if a_pass != b_pass:
        require = True
        reasons.append("通过/失败判定不一致")
    if dim_diffs:
        bad = [d for d in dim_diffs if d >= config.DIM_DIFF_TRIGGER]
        if bad:
            require = True
            reasons.append(f"维度 0-5 分差 ≥ {config.DIM_DIFF_TRIGGER:.0f}（{len(bad)} 项）")
    return {"diff_q": round(diff, 2), "adjudication_required": require, "reasons": reasons}


# ---------------------------------------------------------------- 维度聚合

def aggregate_dimension_scores(task_contribs: list[dict], difficulty_weights: dict) -> dict:
    """跨任务、跨运行聚合维度百分制。

    task_contribs: [{"task_id","level","dimension_id","score_100"(该任务多次运行均值, 仅合格运行)}]
    同一 task×dimension 先对运行取均值（调用方保证），再按难度权重加权。
    返回 {dimension_id: {"score_100":..., "weight_base":..., "tasks":[...]}}；无贡献的维度不在 dict 中（NA）。
    """
    by_dim: dict[str, list[dict]] = {}
    for c in task_contribs:
        by_dim.setdefault(c["dimension_id"], []).append(c)
    out: dict[str, Any] = {}
    for dim, items in by_dim.items():
        num = 0.0
        den = 0.0
        task_ids = []
        for it in items:
            dw = float(difficulty_weights.get(it.get("level", "L2"), 1.5))
            num += dw * float(it["score_100"])
            den += dw
            task_ids.append(it["task_id"])
        out[dim] = {
            "score_100": round(num / den, 2) if den else None,
            "difficulty_weight_sum": round(den, 2),
            "task_count": len(set(task_ids)),
            "task_ids": sorted(set(task_ids)),
        }
    return out


def weighted_total(dim_scores: dict[str, Optional[float]], weights: dict[str, float]) -> dict:
    """计算正式分（原始权重 /100）与重归一化参考分，并披露覆盖率。

    dim_scores: {d1: 82.5 或 None(NA)}
    weights: {d1:22,...}（合计 100，可能含 0）
    """
    total_w = sum(float(w) for w in weights.values())
    measured_w = 0.0
    acc = 0.0
    rows = []
    for dim, w in weights.items():
        w = float(w)
        score = dim_scores.get(dim)
        measured = score is not None
        contrib = None
        if measured:
            measured_w += w
            acc += w * float(score)
            contrib = round(w * float(score) / 100.0, 3)
        rows.append({"dimension_id": dim, "weight": w, "score_100": score,
                     "measured": measured, "contribution": contrib,
                     "zero_weight": w == 0})
    formal = round(acc / 100.0, 2)
    renorm = round(acc / measured_w, 2) if measured_w > 0 else None
    coverage = round(measured_w / total_w * 100, 1) if total_w else 0.0
    return {
        "formal_total": formal,                 # 未测维度按原始权重缺失（不补 0 分语义，仅加权和/100）
        "renormalized_total": renorm,            # 仅已测维度重归一化的参考分
        "weight_coverage_pct": coverage,
        "measured_weight": round(measured_w, 1),
        "total_weight": total_w,
        "rows": rows,
    }


# ---------------------------------------------------------------- CPST

def cpst(cost_rows: list[dict], passing_run_count: int, hourly_rate_default: float) -> dict:
    """CPST 双口径（含/不含返工）。

    cost_rows: 每次运行的成本分项（seat_amortized/credits/addon/rework_minutes/hourly_rate）。
    分母为通过的独立运行数（成功任务执行数）；失败运行投入计入分子。
    """
    seat = sum(float(r.get("seat_amortized") or 0) for r in cost_rows)
    credits = sum(float(r.get("credits_cny") or 0) for r in cost_rows)
    addon = sum(float(r.get("addon_cny") or 0) for r in cost_rows)
    rework_min = sum(float(r.get("rework_minutes") or 0) for r in cost_rows)
    # 返工成本优先用记录中的 rework_cny，否则按小时费率折算
    rework = sum(float(r.get("rework_cny") or 0) for r in cost_rows)
    if rework == 0 and rework_min:
        rate = sum(float(r.get("hourly_rate") or hourly_rate_default) for r in cost_rows) / max(len(cost_rows), 1)
        rework = rework_min * rate / 60.0
    base = seat + credits + addon
    incl = base + rework
    n = max(int(passing_run_count), 0)
    return {
        "currency": "CNY",
        "seat_amortized": round(seat, 2),
        "credits": round(credits, 2),
        "addon": round(addon, 2),
        "rework": round(rework, 2),
        "rework_minutes": round(rework_min, 1),
        "total_excl_rework": round(base, 2),
        "total_incl_rework": round(incl, 2),
        "successful_runs": n,
        "cpst_excl_rework": round(base / n, 2) if n else None,
        "cpst_incl_rework": round(incl / n, 2) if n else None,
        "denominator_note": "分母=通过 G1-G4 且 q>=60 的独立运行数；失败运行成本计入分子",
    }


def cost_score_band(cpst_value: Optional[float], baseline: float) -> Optional[float]:
    """按 d9 锚点倍数带给出 0-5 分（用于成本维度辅助评定；最终以评分员锚点为准）。"""
    if cpst_value is None or not baseline:
        return None
    r = cpst_value / baseline
    if r >= 2: return 0.0
    if r >= 1.5: return 1.0
    if r >= 1.0: return 2.0
    if r >= 0.8: return 3.0
    if r >= 0.5: return 4.0
    return 5.0


# ---------------------------------------------------------------- pass^k

def pass_k(groups: dict[str, list[dict]], ks=(2, 3)) -> dict:
    """pass^k：k 次独立运行全部通过的任务组比例。

    groups: {(product_id, task_id): [{"run_index":1,"passed":bool,"independent":bool}, ...]}
    仅统计独立运行（independent=True）；禁止把同会话重试当独立运行。
    同时给 pass@1（不得作为稳定性结论）。
    """
    total_runs = 0
    passed_runs = 0
    result: dict[str, Any] = {"pass_at_1": None, "groups_total": len(groups)}
    for gkey, runs in groups.items():
        indep = [r for r in runs if r.get("independent", True)]
        total_runs += len(indep)
        passed_runs += sum(1 for r in indep if r["passed"])
    result["pass_at_1"] = round(passed_runs / total_runs, 4) if total_runs else None
    for k in ks:
        eligible = 0
        allpass = 0
        for gkey, runs in groups.items():
            indep = sorted([r for r in runs if r.get("independent", True)],
                           key=lambda r: r.get("run_index", 0))
            if len(indep) < k:
                continue
            eligible += 1
            if all(r["passed"] for r in indep[:k]):
                allpass += 1
        result[f"pass^{k}"] = round(allpass / eligible, 4) if eligible else None
        result[f"pass^{k}_groups"] = eligible
        result[f"pass^{k}_allpass_groups"] = allpass
    return result
