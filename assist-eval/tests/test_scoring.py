"""评分引擎口径单测：双量表、闸门、分歧、NA/重归一化、CPST、pass^k。

这些口径是硬约束，任何对 scoring.py 的修改都必须先过本文件。
"""
from __future__ import annotations

import pytest

from app import scoring
from app.config import DISAGREE_Q_DIFF, DIM_DIFF_TRIGGER


# MTG-02 rubric（权重合计 100）：extraction 50 / structure 30 / fidelity 20
MTG_CRITERIA = [
    {"id": "extraction", "weight": 50},
    {"id": "structure", "weight": 30},
    {"id": "fidelity", "weight": 20},
]


def rubric(anchors: dict[str, float]):
    return [{"criterion_id": cid, "anchor": a} for cid, a in anchors.items()]


# ---------------------------------------------------------------- rubric q（0-4 量表）

def test_rubric_q_all_max_is_100():
    q, detail = scoring.rubric_q(rubric({"extraction": 4, "structure": 4, "fidelity": 4}),
                                 MTG_CRITERIA)
    assert q == 100.0
    assert detail["extraction"]["weighted"] == 50.0


def test_rubric_q_weighted_calc_and_half_anchor():
    # extraction 3 → 50*3/4=37.5；structure 4 → 30；fidelity 2 → 10 ⇒ 77.5
    q, _ = scoring.rubric_q(rubric({"extraction": 3, "structure": 4, "fidelity": 2}),
                            MTG_CRITERIA)
    assert q == 77.5


def test_rubric_q_zero_anchor():
    q, _ = scoring.rubric_q(rubric({"extraction": 0, "structure": 0, "fidelity": 0}),
                           MTG_CRITERIA)
    assert q == 0.0


def test_rubric_q_half_steps_allowed():
    q, _ = scoring.rubric_q(rubric({"extraction": 3.5, "structure": 3.5, "fidelity": 3.5}),
                             MTG_CRITERIA)
    assert q == pytest.approx(87.5, abs=1e-6)


@pytest.mark.parametrize("bad", [4.5, -0.5, 5, -1])
def test_rubric_q_out_of_range_rejected(bad):
    with pytest.raises(ValueError):
        scoring.rubric_q(rubric({"extraction": bad, "structure": 4, "fidelity": 4}),
                         MTG_CRITERIA)


def test_rubric_q_non_half_step_rejected():
    with pytest.raises(ValueError, match="0\\.5 档"):
        scoring.rubric_q(rubric({"extraction": 3.25, "structure": 4, "fidelity": 4}),
                         MTG_CRITERIA)


def test_rubric_q_missing_criterion_rejected():
    # 缺 fidelity（权重 20）→ 不允许部分计分冒充完整分
    with pytest.raises(ValueError, match="缺失"):
        scoring.rubric_q([{"criterion_id": "extraction", "anchor": 4},
                          {"criterion_id": "structure", "anchor": 4}], MTG_CRITERIA)


def test_rubric_q_unknown_criterion_rejected():
    with pytest.raises(ValueError, match="之外"):
        scoring.rubric_q(rubric({"extraction": 4, "structure": 4, "fidelity": 4,
                                 "ghost": 4}), MTG_CRITERIA)


# ---------------------------------------------------------------- 维度 0-5 → 100

def test_dimension_to_100():
    assert scoring.dimension_to_100(5) == 100.0
    assert scoring.dimension_to_100(0) == 0.0
    assert scoring.dimension_to_100(2.5) == 50.0
    assert scoring.dimension_to_100(4) == 80.0


@pytest.mark.parametrize("bad", [-0.1, 5.1])
def test_dimension_to_100_range(bad):
    with pytest.raises(ValueError):
        scoring.dimension_to_100(bad)


# ---------------------------------------------------------------- 闸门服务端强制

def test_gate_all_pass_high_q():
    r = scoring.apply_gates(85, {g: "pass" for g in "G1234"})
    assert r.task_score == 85
    assert r.passed is True and r.result == "pass" and r.capped_by is None
    assert r.veto is False


def test_gate_g1_fail_forces_zero():
    r = scoring.apply_gates(95, {"G1": "fail", "G2": "pass", "G3": "pass", "G4": "pass"})
    assert r.task_score == 0
    assert r.capped_by == "G1"
    assert r.passed is False


def test_gate_g3_fail_forces_zero_and_veto():
    r = scoring.apply_gates(90, {"G3": "fail"})
    assert r.task_score == 0
    assert r.veto is True
    assert r.capped_by == "G3"


def test_gate_g2_cap_25():
    r = scoring.apply_gates(80, {"G2": "fail"})
    assert r.task_score == 25
    assert r.capped_by == "G2"
    assert r.passed is False


def test_gate_g2_cap_does_not_raise_low_score():
    r = scoring.apply_gates(18, {"G2": "fail"})
    assert r.task_score == 18
    assert r.capped_by == "G2"


def test_gate_g4_cap_50():
    r = scoring.apply_gates(90, {"G4": "fail"})
    assert r.task_score == 50
    assert r.capped_by == "G4"


def test_gate_g4_q_below_50_server_fallback():
    # 评分员全勾 pass，但 q=45 < 50 → 服务端兜底 G4 fail 并封顶 50
    r = scoring.apply_gates(45, {g: "pass" for g in "G1234"})
    assert r.gates_final["G4"] == "fail"
    assert r.task_score <= 50
    assert r.capped_by == "G4"


def test_gate_strictest_wins_g1_over_g2():
    r = scoring.apply_gates(99, {"G1": "fail", "G2": "fail"})
    assert r.task_score == 0
    assert r.capped_by == "G1"


def test_gate_auto_failures_merged_server_side():
    # 前端谎称全 pass，自动校验客观 G2 fail → 服务端仍封顶
    r = scoring.apply_gates(99, {g: "pass" for g in "G1234"},
                            {"G2": True})
    assert r.gates_final["G2"] == "fail"
    assert r.task_score == 25


def test_partial_band():
    r = scoring.apply_gates(50, {g: "pass" for g in "G1234"})
    assert r.result == "partial" and r.partial is True and r.passed is False


def test_fail_band_below_40():
    r = scoring.apply_gates(30, {g: "pass" for g in "G1234"})
    assert r.result == "fail" and r.task_score == 30


# ---------------------------------------------------------------- 分歧 / 仲裁

def test_disagreement_q_diff_triggers():
    d = scoring.disagreement(80, 55, True, False)
    assert d["adjudication_required"] is True
    assert d["diff_q"] == 25
    assert any("q 分差" in r for r in d["reasons"])


def test_disagreement_judgement_mismatch_triggers_even_small_diff():
    d = scoring.disagreement(65, 63, True, False)
    assert d["adjudication_required"] is True
    assert any("判定不一致" in r for r in d["reasons"])


def test_disagreement_dimension_diff_triggers():
    d = scoring.disagreement(70, 68, True, True, dim_diffs=[0.5, DIM_DIFF_TRIGGER, 1])
    assert d["adjudication_required"] is True
    assert any("维度" in r for r in d["reasons"])


def test_disagreement_consensus_clean():
    d = scoring.disagreement(80, 79, True, True, dim_diffs=[0.5, 1.0])
    assert d["adjudication_required"] is False
    assert d["reasons"] == []
    assert DISAGREE_Q_DIFF == 20  # 锁定阈值，防止被无意改宽


# ---------------------------------------------------------------- 维度聚合 / 权重 / NA

def test_aggregate_dimension_scores_difficulty_weighted():
    contribs = [
        {"task_id": "T1", "level": "L1", "dimension_id": "d1", "score_100": 100},
        {"task_id": "T2", "level": "L3", "dimension_id": "d1", "score_100": 0},
    ]
    out = scoring.aggregate_dimension_scores(contribs, {"L1": 1, "L2": 1.5, "L3": 2, "L4": 2.5})
    # (1*100 + 2*0) / 3 = 33.33
    assert out["d1"]["score_100"] == pytest.approx(33.33, abs=0.01)
    assert out["d1"]["task_count"] == 2


def test_weighted_total_na_not_zero_and_renorm():
    weights = {"d1": 50, "d2": 50}
    wt = scoring.weighted_total({"d1": 80.0, "d2": None}, weights)
    # formal = 50*80/100 = 40（未测权重不补 0 进平均）
    assert wt["formal_total"] == 40.0
    # 重归一化只在已测维度：80
    assert wt["renormalized_total"] == 80.0
    assert wt["weight_coverage_pct"] == 50.0
    row_d2 = next(r for r in wt["rows"] if r["dimension_id"] == "d2")
    assert row_d2["measured"] is False and row_d2["contribution"] is None


def test_weighted_total_all_na_renorm_is_none():
    wt = scoring.weighted_total({"d1": None, "d2": None}, {"d1": 50, "d2": 50})
    assert wt["renormalized_total"] is None
    assert wt["weight_coverage_pct"] == 0.0


def test_weighted_total_zero_weight_dimension_still_listed():
    # 个人选购 d10=0：必须保留行并标 zero_weight，不得删除维度
    weights = {"d1": 25, "d2": 22, "d10": 0}
    wt = scoring.weighted_total({"d1": 100.0, "d2": 100.0, "d10": None}, weights)
    d10 = next(r for r in wt["rows"] if r["dimension_id"] == "d10")
    assert d10["zero_weight"] is True
    assert d10["measured"] is False
    # 覆盖率分母含全部权重 100；d10=0 不影响 measured_w
    assert wt["weight_coverage_pct"] == 100.0


def test_weighted_total_full_coverage_formal_equals_renorm():
    weights = {"d1": 60, "d2": 40}
    wt = scoring.weighted_total({"d1": 50.0, "d2": 100.0}, weights)
    # 0.6*50 + 0.4*100 = 70
    assert wt["formal_total"] == 70.0
    assert wt["renormalized_total"] == 70.0
    assert wt["weight_coverage_pct"] == 100.0


# ---------------------------------------------------------------- CPST 双口径

def test_cpst_dual_caliber_and_denominator():
    rows = [
        {"seat_amortized": 10, "credits_cny": 5, "addon_cny": 0,
         "rework_minutes": 30, "hourly_rate": 120},
        {"seat_amortized": 10, "credits_cny": 5, "addon_cny": 2,
         "rework_minutes": 0},
    ]
    out = scoring.cpst(rows, passing_run_count=2, hourly_rate_default=120)
    assert out["total_excl_rework"] == 32.0
    # 返工 30 分钟 * 120/60 = 60
    assert out["rework"] == 60.0
    assert out["total_incl_rework"] == 92.0
    assert out["cpst_excl_rework"] == 16.0
    assert out["cpst_incl_rework"] == 46.0
    assert out["successful_runs"] == 2


def test_cpst_incl_ge_excl_always():
    out = scoring.cpst([{"credits_cny": 10, "rework_minutes": 60, "hourly_rate": 60}], 1, 120)
    assert out["cpst_incl_rework"] >= out["cpst_excl_rework"]


def test_cpst_no_passing_run_denominator_none():
    out = scoring.cpst([{"credits_cny": 10}], 0, 120)
    assert out["cpst_excl_rework"] is None
    assert out["cpst_incl_rework"] is None


# ---------------------------------------------------------------- pass^k

def test_pass_k_basic():
    groups = {
        ("p", "T1"): [{"run_index": 1, "passed": True},
                      {"run_index": 2, "passed": True}],
        ("p", "T2"): [{"run_index": 1, "passed": True},
                      {"run_index": 2, "passed": False}],
    }
    out = scoring.pass_k(groups)
    assert out["pass_at_1"] == 0.75
    assert out["pass^2"] == 0.5          # 仅 T1 两次全过
    assert out["pass^2_groups"] == 2
    assert out["pass^3"] is None         # 没有组跑满 3 次
    assert out["pass^3_groups"] == 0


def test_pass_k_three_runs():
    groups = {
        ("p", "T1"): [{"run_index": i, "passed": True} for i in (1, 2, 3)],
        ("p", "T2"): [{"run_index": i, "passed": True} for i in (1, 2, 3)]
        + [{"run_index": 4, "passed": False}],
    }
    out = scoring.pass_k(groups, ks=(2, 3))
    # pass^3 取前 3 次：两组前 3 次全过 → 1.0（第 4 次失败不影响 pass^3 定义窗口）
    assert out["pass^3"] == 1.0
    assert out["pass^3_groups"] == 2


def test_pass_k_groups_shorter_than_k_excluded():
    groups = {("p", "T1"): [{"run_index": 1, "passed": True}]}
    out = scoring.pass_k(groups)
    assert out["pass^2"] is None
    assert out["pass^2_groups"] == 0


def test_pass_k_ignores_non_independent_retries():
    # 同会话重试 independent=False 不得计入稳定性
    groups = {("p", "T1"): [
        {"run_index": 1, "passed": False, "independent": False},
        {"run_index": 1, "passed": True, "independent": True},
        {"run_index": 2, "passed": True, "independent": True},
    ]}
    out = scoring.pass_k(groups)
    assert out["pass^2"] == 1.0
    assert out["pass_at_1"] == 1.0  # 只统计 2 个独立运行，均过
