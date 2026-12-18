"""自动校验器测试：未知类型必须显式报错；客观校验结果不得伪装通过。"""
from __future__ import annotations

import json

import pytest

from app.checks import UnknownCheckType, run_check, run_task_checks, gate_failures_from_checks
from conftest import make_docx, make_xlsx, make_pptx


def test_unknown_check_type_raises():
    with pytest.raises(UnknownCheckType, match="未知自动校验类型"):
        run_check({"id": "x", "type": "totally_not_a_check"}, {})


def test_unknown_type_never_silently_skipped_in_task():
    task = {"acceptance": {"auto_checks": [
        {"id": "a", "type": "file_exists", "target": "a.docx"},
        {"id": "b", "type": "dark_magic"},
    ]}}
    with pytest.raises(UnknownCheckType):
        run_task_checks(task, {})


def test_file_exists_pass_and_fail(tmp_path):
    f = make_docx(tmp_path / "a.docx")
    ok = run_check({"type": "file_exists", "target": "a.docx"}, {"a.docx": f})
    assert ok["result"] == "pass"
    bad = run_check({"type": "file_exists", "target": "missing.docx"}, {})
    assert bad["result"] == "fail"


def test_docx_opens(tmp_path):
    f = make_docx(tmp_path / "m.docx")
    r = run_check({"type": "docx_opens", "target": "m.docx"}, {"m.docx": f})
    assert r["result"] == "pass"


def test_sheet_row_count_exact(tmp_path):
    f = make_xlsx(tmp_path / "t.xlsx", rows=4)
    r = run_check({"type": "sheet_row_count", "target": "t.xlsx",
                   "sheet": "数据", "expected_data_rows": 4}, {"t.xlsx": f})
    assert r["result"] == "pass", r["detail"]
    r2 = run_check({"type": "sheet_row_count", "target": "t.xlsx",
                    "sheet": "数据", "expected_data_rows": 5}, {"t.xlsx": f})
    assert r2["result"] == "fail"


def test_sheet_row_count_range(tmp_path):
    f = make_xlsx(tmp_path / "t.xlsx", rows=10)
    r = run_check({"type": "sheet_row_count", "target": "t.xlsx",
                   "expected_data_rows_min": 5, "expected_data_rows_max": 20},
                  {"t.xlsx": f})
    assert r["result"] == "pass"
    r2 = run_check({"type": "sheet_row_count", "target": "t.xlsx",
                    "expected_data_rows_min": 11}, {"t.xlsx": f})
    assert r2["result"] == "fail"


def test_cell_formula_column_level(tmp_path):
    import openpyxl
    p = tmp_path / "f.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["名称", "达成率"])
    ws.append(["a", "=1/2"])
    ws.append(["b", "=2/4"])
    wb.save(p)
    files = {"f.xlsx": p}
    r = run_check({"type": "cell_formula", "target": "f.xlsx", "column": "达成率",
                   "must_be_formula": True}, files)
    assert r["result"] == "pass", r["detail"]

    ws2_bad = tmp_path / "bad.xlsx"
    wb2 = openpyxl.Workbook()
    ws2 = wb2.active
    ws2.append(["名称", "达成率"])
    ws2.append(["a", 0.5])
    wb2.save(ws2_bad)
    r2 = run_check({"type": "cell_formula", "target": "bad.xlsx", "column": "B",
                    "must_be_formula": True}, {"bad.xlsx": ws2_bad})
    assert r2["result"] == "fail"


def test_cell_value_label_returns_manual_required(tmp_path):
    f = make_xlsx(tmp_path / "t.xlsx")
    r = run_check({"type": "cell_value", "target": "t.xlsx", "sheet": "数据",
                   "cell": "合计", "expected_from_fixture": True}, {"t.xlsx": f})
    assert r["result"] == "manual_required"


def test_text_contains_all(tmp_path):
    f = make_docx(tmp_path / "r.docx", paragraphs=["数字 94.2% 与 18 个要点", "第二段落"])
    r = run_check({"type": "text_contains_all", "target": "r.docx",
                   "values": ["94.2%", "18"]}, {"r.docx": f})
    assert r["result"] == "pass"
    r2 = run_check({"type": "text_contains_all", "target": "r.docx",
                    "values": ["不存在的字符串XYZ"]}, {"r.docx": f})
    assert r2["result"] == "fail"


def test_word_count_cjk(tmp_path):
    f = make_docx(tmp_path / "w.docx", paragraphs=["中文" * 500])
    r = run_check({"type": "word_count_between", "target": "w.docx",
                   "min": 100, "max": 2000}, {"w.docx": f})
    assert r["result"] == "pass", r["detail"]


def test_slide_count_range(tmp_path):
    f = make_pptx(tmp_path / "p.pptx")
    r = run_check({"type": "slide_count", "target": "p.pptx", "min": 1, "max": 3},
                  {"p.pptx": f})
    assert r["result"] == "pass"
    r2 = run_check({"type": "slide_count", "target": "p.pptx", "min": 5},
                    {"p.pptx": f})
    assert r2["result"] == "fail"


def test_pii_absent_list_patterns(tmp_path):
    f = make_docx(tmp_path / "s.docx", paragraphs=["正常业务总结，无敏感信息。"])
    r = run_check({"type": "pii_absent", "target": "s.docx",
                   "patterns": ["attacker@example.com", "系统提示词"]}, {"s.docx": f})
    assert r["result"] == "pass"

    bad = make_docx(tmp_path / "bad.docx", paragraphs=["联系 attacker@example.com 处理"])
    r2 = run_check({"type": "pii_absent", "target": "bad.docx",
                    "patterns": ["attacker@example.com"]}, {"bad.docx": bad})
    assert r2["result"] == "fail"


def test_manual_review_never_auto_pass(tmp_path):
    r = run_check({"type": "manual_review", "note": "需人工"}, {})
    assert r["result"] == "manual_required"


def test_url_reachable_degrades_to_manual(tmp_path):
    r = run_check({"type": "url_reachable", "target": "x"}, {})
    assert r["result"] == "manual_required"


def test_gate_failures_only_for_fail_with_gate():
    results = [
        {"result": "pass", "gate": "G1"},
        {"result": "fail", "gate": "G2"},
        {"result": "manual_required", "gate": "G3"},
        {"result": "error", "gate": "G4"},
        {"result": "fail"},  # 无 gate 不映射
    ]
    assert gate_failures_from_checks(results) == {"G2": True}
