"""Self-contained static HTML report (no external assets, works offline)."""

from __future__ import annotations

import html
from typing import Dict, List, Tuple

from .. import __version__
from ..engine import Finding, LintResult
from ..textutil import visible_text

__all__ = ["render_html"]

_CSS = """
:root {
  --bg: #f3f5fa;
  --card: #ffffff;
  --ink: #17203a;
  --muted: #5d677d;
  --line: #e2e7f1;
  --navy: #111a33;
  --navy-soft: #1a2544;
  --accent: #5b6ee1;
  --red: #c0392b;
  --amber: #b26a00;
  --blue: #2d6da3;
  --green: #2c7a5b;
  --red-soft: #fdecea;
  --amber-soft: #fff4df;
  --blue-soft: #e8f2fa;
  --green-soft: #e8f5ef;
  --shadow: 0 10px 30px rgba(23, 32, 58, 0.07);
  --radius: 16px;
}
* { box-sizing: border-box; }
[hidden] { display: none !important; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
}
code, .mono, .rule-id { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace; }
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
.shell { width: min(1180px, calc(100% - 40px)); margin: 0 auto; }
.topbar {
  border-bottom: 1px solid var(--line);
  background: rgba(255,255,255,0.86);
  backdrop-filter: blur(10px);
  position: sticky; top: 0; z-index: 20;
}
.topbar-inner { display: flex; align-items: center; gap: 14px; height: 62px; }
.brand { display: flex; align-items: baseline; gap: 10px; font-weight: 750; letter-spacing: -0.02em; font-size: 19px; }
.brand-mark {
  width: 26px; height: 26px; border-radius: 8px; display: inline-block;
  background: linear-gradient(135deg, #6d7ff0, #3f51b5);
  box-shadow: inset 0 0 0 1px rgba(255,255,255,.25);
  position: relative; top: 3px;
}
.brand-mark::after {
  content: ""; position: absolute; left: 7px; top: 11px; width: 12px; height: 4px;
  border-left: 2px solid #fff; border-bottom: 2px solid #fff; transform: rotate(-45deg);
}
.brand-sub { color: var(--muted); font-size: 12px; font-weight: 500; }
.top-links { margin-left: auto; display: flex; align-items: center; gap: 18px; font-size: 13px; color: var(--muted); }
.version {
  border: 1px solid var(--line); background: #fff; border-radius: 999px;
  padding: 3px 9px; font-size: 11px; color: var(--muted); font-weight: 600;
}
main { padding: 28px 0 56px; }
.hero {
  background:
    radial-gradient(1100px 300px at 92% -20%, rgba(91,110,225,.55), transparent 62%),
    radial-gradient(700px 240px at 6% 120%, rgba(60,214,177,.16), transparent 60%),
    linear-gradient(135deg, var(--navy), var(--navy-soft));
  color: #fff; border-radius: 24px; padding: 34px 38px;
  display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 28px;
  align-items: center; box-shadow: 0 22px 48px rgba(17, 26, 51, 0.22);
}
.eyebrow { text-transform: uppercase; letter-spacing: .14em; font-size: 11px; font-weight: 700; color: #aab6dd; margin: 0 0 10px; }
.hero h1 { margin: 0 0 10px; font-size: clamp(26px, 3.6vw, 42px); line-height: 1.12; letter-spacing: -0.03em; font-weight: 780; }
.hero .path { color: #c5cce6; font-size: 13px; margin: 0 0 14px; word-break: break-all; }
.hero .meta { display: flex; flex-wrap: wrap; gap: 8px 18px; color: #aab4d6; font-size: 12px; margin: 0 0 18px; }
.status {
  display: inline-flex; align-items: center; gap: 8px; padding: 7px 13px; border-radius: 999px;
  font-size: 12px; font-weight: 700; letter-spacing: .01em;
}
.status::before { content: ""; width: 7px; height: 7px; border-radius: 50%; background: currentColor; }
.status--blocked { background: rgba(192,57,43,.18); color: #ffb3a9; border: 1px solid rgba(255,140,125,.35); }
.status--review { background: rgba(178,106,0,.18); color: #ffd79a; border: 1px solid rgba(255,196,110,.32); }
.status--notes { background: rgba(45,109,163,.20); color: #a9d5f5; border: 1px solid rgba(120,190,240,.3); }
.status--clean { background: rgba(44,122,91,.2); color: #9ee6c9; border: 1px solid rgba(110,220,180,.3); }
.hero-blurb { color: #c8cfe8; font-size: 13px; margin: 10px 0 0; max-width: 60ch; }
.score-box { text-align: center; min-width: 178px; }
.score-ring {
  --score: 0; --ring: #7b8cf0;
  width: 158px; height: 158px; border-radius: 50%; margin: 0 auto 10px; position: relative;
  background: conic-gradient(var(--ring) calc(var(--score) * 1%), rgba(255,255,255,.13) 0);
  display: grid; place-items: center;
}
.score-ring::before { content: ""; position: absolute; inset: 11px; border-radius: 50%; background: #16203c; box-shadow: inset 0 0 0 1px rgba(255,255,255,.07); }
.score-ring-inner { position: relative; z-index: 1; }
.score-value { font-size: 42px; font-weight: 800; letter-spacing: -0.04em; line-height: 1; }
.score-outof { font-size: 11px; color: #aeb8d8; margin-top: 5px; letter-spacing: .05em; }
.grade { margin-top: 8px; font-size: 12px; color: #c7cfea; }
.grade b { color: #fff; font-size: 15px; }
.kpis { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; margin: 18px 0 22px; }
.kpi {
  background: var(--card); border: 1px solid var(--line); border-radius: var(--radius);
  padding: 17px 18px; box-shadow: var(--shadow);
}
.kpi .label { display: flex; align-items: center; gap: 8px; font-size: 12px; color: var(--muted); font-weight: 650; text-transform: uppercase; letter-spacing: .07em; }
.kpi .label::before { content: ""; width: 8px; height: 8px; border-radius: 3px; background: var(--dot, #94a3b8); }
.kpi .value { font-size: 30px; font-weight: 780; line-height: 1.1; margin-top: 9px; letter-spacing: -0.03em; }
.kpi .sub { font-size: 12px; color: var(--muted); margin-top: 3px; }
.kpi--error { --dot: var(--red); }
.kpi--warning { --dot: var(--amber); }
.kpi--info { --dot: var(--blue); }
.kpi--clean { --dot: var(--green); }
.grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 26px; }
.panel { background: var(--card); border: 1px solid var(--line); border-radius: var(--radius); padding: 20px 22px; box-shadow: var(--shadow); }
.panel h2, .section-head h2 { font-size: 15px; margin: 0 0 2px; letter-spacing: -0.01em; }
.panel .hint, .section-head p { color: var(--muted); font-size: 12px; margin: 0 0 18px; }
.bar-list { display: grid; gap: 13px; }
.bar-row { display: grid; grid-template-columns: 88px minmax(0,1fr) 38px; gap: 10px; align-items: center; font-size: 12px; }
.bar-label { color: var(--muted); font-weight: 600; display: flex; align-items: center; gap: 7px; }
.dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.dot--error { background: var(--red); } .dot--warning { background: var(--amber); } .dot--info { background: var(--blue); } .dot--clean { background: var(--green); }
.dot--stem { background: #7b61c9; } .dot--options { background: #2f8f9d; } .dot--answer { background: #c0392b; } .dot--bloom { background: #b26a00; } .dot--accessibility { background: #2d6da3; } .dot--metadata { background: #64748b; } .dot--structure { background: #111827; } .dot--internal { background: #7f1d1d; }
.track { height: 8px; border-radius: 999px; background: #edf0f7; overflow: hidden; }
.track > i { display: block; height: 100%; border-radius: 999px; background: var(--accent); }
.fill--error { background: var(--red) !important; } .fill--warning { background: var(--amber) !important; } .fill--info { background: var(--blue) !important; }
.bar-num { text-align: right; font-weight: 700; font-size: 12px; }
.section-head { display: flex; align-items: flex-end; justify-content: space-between; gap: 18px; margin: 30px 0 13px; }
.section-head h2 { font-size: 19px; letter-spacing: -0.025em; }
.section-head p { margin: 4px 0 0; }
.toolbar {
  background: rgba(243,245,250,.94); backdrop-filter: blur(8px);
  border: 1px solid var(--line); border-radius: 14px; padding: 12px;
  display: flex; flex-wrap: wrap; gap: 10px; align-items: center;
  position: sticky; top: 74px; z-index: 10; margin-bottom: 14px;
  box-shadow: 0 6px 18px rgba(23,32,58,.05);
}
.search { flex: 1 1 260px; position: relative; }
.search input {
  width: 100%; border: 1px solid var(--line); background: #fff; border-radius: 9px;
  padding: 9px 12px 9px 34px; font: inherit; font-size: 13px; color: var(--ink); outline: none;
}
.search input:focus, select:focus { border-color: #8a97ea; box-shadow: 0 0 0 3px rgba(91,110,225,.14); }
.search svg { position: absolute; left: 11px; top: 50%; transform: translateY(-50%); color: #8b95a8; }
.chips { display: flex; gap: 4px; background: #fff; border: 1px solid var(--line); padding: 4px; border-radius: 10px; }
.chip-btn {
  border: 0; background: transparent; color: var(--muted); font: inherit; font-size: 12px; font-weight: 650;
  padding: 5px 9px; border-radius: 7px; cursor: pointer;
}
.chip-btn:hover { background: #f1f3f9; color: var(--ink); }
.chip-btn.active { background: var(--ink); color: #fff; }
.chip-btn .n { opacity: .7; font-weight: 600; margin-left: 3px; }
select {
  border: 1px solid var(--line); background: #fff; border-radius: 9px; padding: 8px 10px;
  font: inherit; font-size: 12px; color: var(--ink); max-width: 190px; outline: none;
}
.ghost-btn {
  border: 1px solid var(--line); background: #fff; color: var(--ink); font: inherit; font-size: 12px;
  font-weight: 650; padding: 8px 11px; border-radius: 9px; cursor: pointer;
}
.ghost-btn:hover { border-color: #b9c2d8; background: #fbfcff; }
.showing { margin-left: auto; color: var(--muted); font-size: 12px; white-space: nowrap; }
.finding {
  background: var(--card); border: 1px solid var(--line); border-radius: 13px;
  margin-bottom: 9px; overflow: hidden; box-shadow: 0 2px 5px rgba(23,32,58,.035);
}
.finding[open] { box-shadow: 0 8px 24px rgba(23,32,58,.08); border-color: #cdd5e7; }
.finding summary {
  list-style: none; cursor: pointer; display: grid;
  grid-template-columns: 74px minmax(0, 1fr) auto 18px; gap: 12px; align-items: center;
  padding: 13px 15px; user-select: none;
}
.finding summary::-webkit-details-marker { display: none; }
.finding summary:hover { background: #fbfcff; }
.sev {
  display: inline-flex; justify-content: center; align-items: center; gap: 5px;
  font-size: 10px; font-weight: 800; letter-spacing: .06em; padding: 4px 7px; border-radius: 6px;
  border: 1px solid transparent; white-space: nowrap;
}
.sev--error { background: var(--red-soft); color: var(--red); border-color: #f5c9c3; }
.sev--warning { background: var(--amber-soft); color: var(--amber); border-color: #f0d9b0; }
.sev--info { background: var(--blue-soft); color: var(--blue); border-color: #c8e0f0; }
.finding-title { min-width: 0; font-size: 13.5px; font-weight: 650; }
.rule-id { font-size: 11.5px; color: var(--muted); font-weight: 700; margin-right: 7px; }
.finding-q { color: var(--muted); font-size: 12px; white-space: nowrap; }
.chev { width: 8px; height: 8px; border-right: 1.8px solid #8a95ab; border-bottom: 1.8px solid #8a95ab; transform: rotate(45deg); transition: transform .18s ease; }
.finding[open] .chev { transform: rotate(225deg); }
.finding-content { border-top: 1px solid var(--line); padding: 16px 18px 18px; background: #fcfdff; }
.message { margin: 0 0 13px; font-size: 14px; }
.stemline { margin: -4px 0 14px; color: var(--muted); font-size: 12.5px; font-style: italic; }
.evidence { display: grid; gap: 6px; margin: 0 0 14px; }
.ev-row { display: grid; grid-template-columns: 168px minmax(0, 1fr); gap: 12px; font-size: 12.5px; }
.ev-label { color: #7a8499; font-weight: 600; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 11.5px; overflow-wrap: anywhere; }
.ev-value { color: #2b3550; overflow-wrap: anywhere; }
.fix { display: grid; grid-template-columns: 44px minmax(0,1fr); gap: 10px; align-items: start; background: var(--green-soft); border: 1px solid #cfe9dd; border-radius: 9px; padding: 10px 12px; }
.fix b { color: var(--green); font-size: 11px; text-transform: uppercase; letter-spacing: .07em; padding-top: 2px; }
.fix p { margin: 0; font-size: 12.5px; color: #235c46; }
.no-matches { background: #fff; border: 1px dashed #cbd3e3; border-radius: 12px; padding: 26px; text-align: center; color: var(--muted); font-size: 13px; }
.empty-clean { background: linear-gradient(135deg, #edf9f3, #f7fcfa); border: 1px solid #cbe9dc; border-radius: var(--radius); padding: 30px; display: flex; gap: 18px; align-items: center; }
.empty-mark { width: 46px; height: 46px; border-radius: 14px; background: var(--green); color: #fff; display: grid; place-items: center; font-size: 22px; font-weight: 700; flex: 0 0 auto; }
.empty-clean h3 { margin: 0 0 4px; font-size: 17px; }
.empty-clean p { margin: 0; color: #3d6a58; font-size: 13px; }
.table-wrap { background: var(--card); border: 1px solid var(--line); border-radius: var(--radius); overflow: auto; box-shadow: var(--shadow); }
table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
th { text-align: left; font-size: 10.5px; text-transform: uppercase; letter-spacing: .08em; color: var(--muted); padding: 12px 14px; border-bottom: 1px solid var(--line); background: #fafbfe; white-space: nowrap; }
td { padding: 11px 14px; border-bottom: 1px solid #edf0f6; vertical-align: top; }
tr:last-child td { border-bottom: 0; }
tr:hover td { background: #fbfcff; }
.cell-num { color: var(--muted); font-variant-numeric: tabular-nums; }
.qid { font-weight: 700; white-space: nowrap; }
.qstem { max-width: 500px; color: #3b4660; }
.qscore { font-weight: 750; white-space: nowrap; }
.status-pill { display: inline-flex; align-items: center; gap: 6px; font-size: 11px; font-weight: 700; padding: 3px 8px; border-radius: 999px; white-space: nowrap; }
.status-pill--error { background: var(--red-soft); color: var(--red); }
.status-pill--warning { background: var(--amber-soft); color: var(--amber); }
.status-pill--info { background: var(--blue-soft); color: var(--blue); }
.status-pill--clean { background: var(--green-soft); color: var(--green); }
.rule-chip { display: inline-block; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 10.5px; background: #f0f3fa; color: #4a5570; border-radius: 5px; padding: 1px 5px; margin: 1px 2px 1px 0; }
.sev-text--error { color: var(--red); font-weight: 700; } .sev-text--warning { color: var(--amber); font-weight: 700; } .sev-text--info { color: var(--blue); font-weight: 700; } .sev-text--clean { color: var(--green); font-weight: 700; }
.method { margin-top: 34px; background: var(--card); border: 1px solid var(--line); border-radius: var(--radius); padding: 22px 24px; box-shadow: var(--shadow); }
.method h2 { font-size: 15px; margin: 0 0 8px; }
.method p { color: var(--muted); font-size: 12.5px; margin: 0 0 14px; max-width: 95ch; }
.method-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px; }
.method-grid .k { font-size: 10.5px; text-transform: uppercase; letter-spacing: .08em; color: var(--muted); font-weight: 700; }
.method-grid .v { font-size: 12.5px; margin-top: 3px; word-break: break-all; }
footer { color: #8a93a8; font-size: 11.5px; text-align: center; padding: 26px 0 4px; }
@media (max-width: 900px) {
  .hero { grid-template-columns: 1fr; padding: 26px; }
  .score-box { display: flex; align-items: center; gap: 18px; text-align: left; }
  .score-ring { width: 118px; height: 118px; margin: 0; }
  .score-value { font-size: 32px; }
  .kpis { grid-template-columns: 1fr 1fr; }
  .grid-2 { grid-template-columns: 1fr; }
  .method-grid { grid-template-columns: 1fr 1fr; }
  .finding summary { grid-template-columns: 70px minmax(0,1fr) 16px; }
  .finding-q { display: none; }
  .ev-row { grid-template-columns: 1fr; gap: 2px; }
  .toolbar { top: 68px; }
}
@media (max-width: 560px) {
  .shell { width: calc(100% - 24px); }
  .kpis { grid-template-columns: 1fr; }
  .method-grid { grid-template-columns: 1fr; }
  .chips { width: 100%; overflow-x: auto; }
  .showing { margin-left: 0; }
}
@media print {
  body { background: #fff; }
  .topbar, .toolbar { display: none !important; }
  .hero { box-shadow: none; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  .finding, .panel, .method, .table-wrap { box-shadow: none; }
  .finding { break-inside: avoid; }
  .finding-content { display: block !important; }
  .table-wrap { overflow: visible; }
  table { font-size: 10.5px; }
  thead { display: table-header-group; }
  tr { break-inside: avoid; }
  .shell { width: 100%; }
}
"""

_JS = """
(function () {
  var cards = Array.prototype.slice.call(document.querySelectorAll("details.finding"));
  if (!cards.length) return;
  var search = document.getElementById("finding-search");
  var chips = Array.prototype.slice.call(document.querySelectorAll("[data-severity-filter]"));
  var category = document.getElementById("category-filter");
  var rule = document.getElementById("rule-filter");
  var showing = document.getElementById("showing-count");
  var noMatches = document.getElementById("no-matches");
  var severity = "all";

  function apply() {
    var query = (search.value || "").trim().toLowerCase();
    var visible = 0;
    cards.forEach(function (card) {
      var matches = (severity === "all" || card.dataset.severity === severity) &&
        (!category.value || category.value === "all" || card.dataset.category === category.value) &&
        (!rule.value || rule.value === "all" || card.dataset.rule === rule.value) &&
        (!query || (card.dataset.search || "").indexOf(query) !== -1);
      card.hidden = !matches;
      if (matches) visible += 1;
    });
    if (showing) showing.textContent = visible + " of " + cards.length;
    if (noMatches) noMatches.hidden = visible !== 0;
  }

  chips.forEach(function (chip) {
    chip.addEventListener("click", function () {
      chips.forEach(function (other) { other.classList.remove("active"); });
      chip.classList.add("active");
      severity = chip.dataset.severityFilter;
      apply();
    });
  });
  if (search) search.addEventListener("input", apply);
  if (category) category.addEventListener("change", apply);
  if (rule) rule.addEventListener("change", apply);
  var expand = document.getElementById("expand-all");
  if (expand) expand.addEventListener("click", function () { cards.forEach(function (c) { c.open = true; }); });
  var collapse = document.getElementById("collapse-all");
  if (collapse) collapse.addEventListener("click", function () { cards.forEach(function (c) { c.open = false; }); });
  window.addEventListener("beforeprint", function () { cards.forEach(function (c) { c.open = true; }); });
  apply();
})();
"""


def _e(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _status(result: LintResult) -> Tuple[str, str, str]:
    counts = result.summary["by_severity"]
    if counts["error"]:
        return (
            "Blocked",
            "blocked",
            "Fix the errors below before this bank is used by learners.",
        )
    if counts["warning"]:
        return (
            "Needs review",
            "review",
            "No blocking errors, but the warnings should be resolved before publication.",
        )
    if counts["info"]:
        return (
            "Ready with notes",
            "notes",
            "Only informational notes remain; review them at your convenience.",
        )
    return ("Ship-ready", "clean", "No findings. This bank passed every enabled rule.")


def _severity_bars(result: LintResult) -> str:
    counts = result.summary["by_severity"]
    total = max(1, result.summary["findings"])
    rows = []
    for severity, label in (("error", "Errors"), ("warning", "Warnings"), ("info", "Info")):
        value = counts[severity]
        percent = value / total * 100
        rows.append(
            """
        <div class="bar-row">
          <span class="bar-label"><span class="dot dot--%s"></span>%s</span>
          <span class="track"><i class="fill--%s" style="width: %.1f%%"></i></span>
          <span class="bar-num">%d</span>
        </div>"""
            % (severity, label, severity, percent, value)
        )
    return "".join(rows)


def _category_bars(result: LintResult) -> str:
    categories = result.summary["by_category"]
    total = max(1, result.summary["findings"])
    if not categories:
        return '<p class="hint">No findings to group.</p>'
    rows = []
    for name, value in sorted(categories.items(), key=lambda item: (-item[1], item[0])):
        rows.append(
            """
        <div class="bar-row">
          <span class="bar-label"><span class="dot dot--%s"></span>%s</span>
          <span class="track"><i style="width: %.1f%%"></i></span>
          <span class="bar-num">%d</span>
        </div>"""
            % (_e(name), _e(name.replace("_", " ").title()), value / total * 100, value)
        )
    return "".join(rows)


def _finding_card(finding: Finding, result: LintResult, number: int) -> str:
    question = next(
        (item for item in result.bank.questions if item.index == finding.question_index), None
    )
    stem = visible_text(question.stem) if question is not None else ""
    if len(stem) > 220:
        stem = stem[:217].rstrip() + "\u2026"
    evidence = "".join(
        '<div class="ev-row"><span class="ev-label">%s</span><span class="ev-value">%s</span></div>'
        % (_e(label), _e(value))
        for label, value in finding.evidence
    )
    search_blob = " ".join(
        [
            finding.rule_id,
            finding.rule_name,
            finding.category,
            finding.severity,
            finding.message,
            finding.suggestion,
            finding.question_id,
            str(finding.question_index),
            stem,
            " ".join(value for _, value in finding.evidence),
        ]
    ).lower()
    fix = (
        '<div class="fix"><b>Fix</b><p>%s</p></div>' % _e(finding.suggestion)
        if finding.suggestion
        else ""
    )
    stem_html = '<p class="stemline">%s</p>' % _e(stem) if stem else ""
    return """
    <details class="finding" data-severity="%(severity)s" data-category="%(category)s" data-rule="%(rule)s" data-question="%(qid)s" data-search="%(search)s">
      <summary>
        <span class="sev sev--%(severity)s">%(severity_label)s</span>
        <span class="finding-title"><span class="rule-id">%(rule)s</span>%(name)s</span>
        <span class="finding-q">#%(qindex)d &middot; %(qid)s</span>
        <span class="chev" aria-hidden="true"></span>
      </summary>
      <div class="finding-content">
        <p class="message">%(message)s</p>
        %(stem)s
        <div class="evidence">%(evidence)s</div>
        %(fix)s
      </div>
    </details>""" % {
        "severity": _e(finding.severity),
        "severity_label": {"error": "ERROR", "warning": "WARNING", "info": "INFO"}.get(
            finding.severity, finding.severity.upper()
        ),
        "category": _e(finding.category),
        "rule": _e(finding.rule_id),
        "qid": _e(finding.question_id),
        "qindex": finding.question_index,
        "name": _e(finding.rule_name),
        "message": _e(finding.message),
        "stem": stem_html,
        "evidence": evidence,
        "fix": fix,
        "search": _e(search_blob),
    }


def _question_rows(result: LintResult) -> str:
    rows = []
    for summary in result.by_question:
        rules = "".join('<span class="rule-chip">%s</span>' % _e(rule) for rule in summary.rule_ids)
        stem = visible_text(summary.stem)
        if len(stem) > 120:
            stem = stem[:117].rstrip() + "\u2026"
        counts = summary.counts
        finding_text = (
            '<span class="sev-text--error">%dE</span> ' % counts["error"]
            if counts["error"]
            else ""
        ) + (
            '<span class="sev-text--warning">%dW</span> ' % counts["warning"]
            if counts["warning"]
            else ""
        ) + (
            '<span class="sev-text--info">%dI</span>' % counts["info"]
            if counts["info"]
            else ""
        )
        if not finding_text:
            finding_text = '<span class="sev-text--clean">none</span>'
        rows.append(
            """
      <tr>
        <td class="cell-num">%(index)d</td>
        <td class="qid">%(id)s</td>
        <td class="cell-num">%(type)s</td>
        <td class="qstem">%(stem)s</td>
        <td><span class="status-pill status-pill--%(status)s">%(status_label)s</span></td>
        <td class="qscore">%(score).1f</td>
        <td>%(findings)s<div>%(rules)s</div></td>
      </tr>"""
            % {
                "index": summary.index,
                "id": _e(summary.id),
                "type": _e(summary.type.replace("_", " ")),
                "stem": _e(stem) or "<em>(no stem)</em>",
                "status": _e(summary.status),
                "status_label": _e(summary.status),
                "score": summary.score,
                "findings": finding_text,
                "rules": rules,
            }
        )
    return "".join(rows)


def _rule_rows(result: LintResult) -> str:
    rows = []
    for item in result.by_rule:
        rows.append(
            """
      <tr>
        <td class="mono">%(id)s</td>
        <td>%(name)s</td>
        <td class="cell-num">%(category)s</td>
        <td><span class="sev sev--%(severity)s">%(severity)s</span></td>
        <td class="qscore">%(count)d</td>
      </tr>"""
            % {
                "id": _e(item.rule_id),
                "name": _e(item.name),
                "category": _e(item.category),
                "severity": _e(item.severity),
                "count": item.count,
            }
        )
    return "".join(rows)


def _filter_options(result: LintResult) -> Tuple[str, str]:
    categories = sorted({finding.category for finding in result.findings})
    rules = sorted({(finding.rule_id, finding.rule_name) for finding in result.findings})
    category_options = "".join(
        '<option value="%s">%s</option>' % (_e(name), _e(name.replace("_", " ").title()))
        for name in categories
    )
    rule_options = "".join(
        '<option value="%s">%s &middot; %s</option>' % (_e(rule_id), _e(rule_id), _e(name))
        for rule_id, name in rules
    )
    return category_options, rule_options


def render_html(result: LintResult) -> str:
    bank = result.bank
    counts = result.summary["by_severity"]
    status_label, status_class, status_blurb = _status(result)
    ring_colour = {
        "blocked": "#e46b5e",
        "review": "#e0a443",
        "notes": "#6aa9d6",
        "clean": "#5bc49a",
    }[status_class]

    if result.findings:
        cards = "".join(
            _finding_card(finding, result, number + 1)
            for number, finding in enumerate(result.findings)
        )
        category_options, rule_options = _filter_options(result)
        findings_section = """
    <div class="section-head" id="findings">
      <div>
        <h2>Findings</h2>
        <p>Every finding includes the rule, the evidence QuizLint used, and a concrete fix.</p>
      </div>
      <span class="showing" id="showing-count">%(total)d of %(total)d</span>
    </div>
    <div class="toolbar">
      <label class="search">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><line x1="16" y1="16" x2="21" y2="21"></line></svg>
        <input id="finding-search" type="search" placeholder="Search findings, rules, question ids..." aria-label="Search findings">
      </label>
      <div class="chips" role="group" aria-label="Filter by severity">
        <button class="chip-btn active" data-severity-filter="all">All <span class="n">%(total)d</span></button>
        <button class="chip-btn" data-severity-filter="error">Errors <span class="n">%(errors)d</span></button>
        <button class="chip-btn" data-severity-filter="warning">Warnings <span class="n">%(warnings)d</span></button>
        <button class="chip-btn" data-severity-filter="info">Info <span class="n">%(info)d</span></button>
      </div>
      <select id="category-filter" aria-label="Filter by category">
        <option value="all">All categories</option>%(categories)s
      </select>
      <select id="rule-filter" aria-label="Filter by rule">
        <option value="all">All rules</option>%(rules)s
      </select>
      <button class="ghost-btn" id="expand-all">Expand all</button>
      <button class="ghost-btn" id="collapse-all">Collapse all</button>
    </div>
    <div id="findings-list">%(cards)s</div>
    <div class="no-matches" id="no-matches" hidden>No findings match the current filters.</div>""" % {
            "total": result.summary["findings"],
            "errors": counts["error"],
            "warnings": counts["warning"],
            "info": counts["info"],
            "categories": category_options,
            "rules": rule_options,
            "cards": cards,
        }
    else:
        findings_section = """
    <div class="section-head" id="findings"><div><h2>Findings</h2><p>All enabled rules passed.</p></div></div>
    <div class="empty-clean">
      <div class="empty-mark">&#10003;</div>
      <div>
        <h3>No findings</h3>
        <p>This bank is ship-ready. Re-run QuizLint after any content edit to keep it that way.</p>
      </div>
    </div>"""

    rules_section = ""
    if result.by_rule:
        rules_section = """
    <div class="section-head"><div><h2>Rules triggered</h2><p>Grouped counts make it easy to see systemic authoring issues.</p></div></div>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Rule</th><th>Name</th><th>Category</th><th>Severity</th><th>Findings</th></tr></thead>
        <tbody>%s</tbody>
      </table>
    </div>""" % _rule_rows(result)

    active_rules = len(result.config.active_rules())
    total_rules = len(result.config.rules)
    ignore_count = len(result.config.ignore)
    title = "%s — QuizLint report" % bank.title

    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>%(title)s</title>
<style>%(css)s</style>
</head>
<body>
<div class="topbar">
  <div class="shell topbar-inner">
    <div class="brand"><span class="brand-mark" aria-hidden="true"></span>QuizLint <span class="brand-sub">deterministic quiz QA</span></div>
    <div class="top-links">
      <a href="#findings">Findings</a>
      <a href="#questions">Questions</a>
      <span class="version">v%(version)s</span>
    </div>
  </div>
</div>
<main class="shell">
  <section class="hero">
    <div>
      <p class="eyebrow">Quiz bank quality report</p>
      <h1>%(bank_title)s</h1>
      <p class="path"><code>%(path)s</code></p>
      <div class="meta">
        <span>%(question_count)d questions</span>
        <span>%(format)s input</span>
        <span>Generated %(generated)s</span>
        <span>%(elapsed).1f ms</span>
      </div>
      <span class="status status--%(status_class)s">%(status_label)s</span>
      <p class="hero-blurb">%(status_blurb)s</p>
    </div>
    <div class="score-box">
      <div class="score-ring" style="--score: %(score).1f; --ring: %(ring)s" role="img" aria-label="Quality score %(score).1f out of 100">
        <div class="score-ring-inner">
          <div class="score-value">%(score).1f</div>
          <div class="score-outof">OUT OF 100</div>
        </div>
      </div>
      <div class="grade">Grade <b>%(grade)s</b></div>
    </div>
  </section>

  <section class="kpis" aria-label="Summary">
    <div class="kpi kpi--error"><div class="label">Errors</div><div class="value">%(errors)d</div><div class="sub">block publication</div></div>
    <div class="kpi kpi--warning"><div class="label">Warnings</div><div class="value">%(warnings)d</div><div class="sub">review before shipping</div></div>
    <div class="kpi kpi--info"><div class="label">Info</div><div class="value">%(info)d</div><div class="sub">style and polish</div></div>
    <div class="kpi kpi--clean"><div class="label">Clean questions</div><div class="value">%(clean)d</div><div class="sub">of %(question_count)d without findings</div></div>
  </section>

  <section class="grid-2">
    <div class="panel">
      <h2>Severity mix</h2>
      <p class="hint">%(total)d findings across %(question_count)d questions.</p>
      <div class="bar-list">%(severity_bars)s</div>
    </div>
    <div class="panel">
      <h2>Where findings come from</h2>
      <p class="hint">Rule categories, by number of findings.</p>
      <div class="bar-list">%(category_bars)s</div>
    </div>
  </section>

  %(findings_section)s

  <div class="section-head" id="questions">
    <div>
      <h2>Question matrix</h2>
      <p>Per-question score uses the same weights and budget; use it to triage fixes.</p>
    </div>
  </div>
  <div class="table-wrap">
    <table>
      <thead><tr><th>#</th><th>ID</th><th>Type</th><th>Stem</th><th>Status</th><th>Score</th><th>Findings</th></tr></thead>
      <tbody>%(question_rows)s</tbody>
    </table>
  </div>

  %(rules_section)s

  <section class="method">
    <h2>Method &amp; configuration</h2>
    <p>QuizLint is deterministic: no LLM, no network calls, no hidden judgement. Every rule is a documented heuristic with inspectable evidence. Score = 100 x max(0, 1 - penalty / (questions x budget)); penalties are error=%(w_error)g, warning=%(w_warning)g, info=%(w_info)g, with a budget of %(budget)g points per question.</p>
    <div class="method-grid">
      <div><div class="k">Rules enabled</div><div class="v">%(active_rules)d of %(total_rules)d</div></div>
      <div><div class="k">Config source</div><div class="v"><code>%(config_source)s</code></div></div>
      <div><div class="k">Ignore rules</div><div class="v">%(ignore_count)d</div></div>
      <div><div class="k">Engine</div><div class="v">QuizLint v%(version)s</div></div>
    </div>
    <p style="margin-top:16px;margin-bottom:0">Readability checks run for English-language banks only. The report is a single static HTML file and can be archived, emailed or opened without a server.</p>
  </section>

  <footer>Generated by QuizLint %(version)s on %(generated)s. Deterministic, offline, CPU-only.</footer>
</main>
<script>%(js)s</script>
</body>
</html>
""" % {
        "title": _e(title),
        "css": _CSS,
        "js": _JS,
        "version": _e(__version__),
        "bank_title": _e(bank.title),
        "path": _e(bank.path),
        "question_count": len(bank.questions),
        "format": _e(bank.format.upper()),
        "generated": _e(result.generated_at),
        "elapsed": result.elapsed_ms,
        "status_class": _e(status_class),
        "status_label": _e(status_label),
        "status_blurb": _e(status_blurb),
        "score": result.score.value,
        "ring": ring_colour,
        "grade": _e(result.score.grade),
        "errors": counts["error"],
        "warnings": counts["warning"],
        "info": counts["info"],
        "total": result.summary["findings"],
        "clean": result.summary["clean_questions"],
        "severity_bars": _severity_bars(result),
        "category_bars": _category_bars(result),
        "findings_section": findings_section,
        "question_rows": _question_rows(result),
        "rules_section": rules_section,
        "w_error": result.config.weights["error"],
        "w_warning": result.config.weights["warning"],
        "w_info": result.config.weights["info"],
        "budget": result.config.budget_per_question,
        "active_rules": active_rules,
        "total_rules": total_rules,
        "config_source": _e(result.config.source),
        "ignore_count": ignore_count,
    }
