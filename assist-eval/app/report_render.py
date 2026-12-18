"""把报告数据渲染为自包含可打印 HTML（浏览器另存为 PDF）。"""
from __future__ import annotations

import html
from typing import Any


def e(v: Any) -> str:
    return html.escape("" if v is None else str(v))


def _score_color(score: float | None) -> str:
    if score is None:
        return "var(--ink-400)"
    if score >= 75:
        return "var(--success-600)"
    if score >= 60:
        return "var(--brand-600)"
    if score >= 40:
        return "var(--warning-600)"
    return "var(--danger-600)"


def render_report_html(data: dict) -> str:
    proj = data["project"]
    lb = data["leaderboard"]
    profile = lb["profile"]
    cpst = data["cpst"]
    events = data["security_events"]
    audit = data["audit"][:60]
    rows = lb["rows"]
    gen = data["generated_at"]

    # ---- 执行摘要排名表 ----
    rank_rows = []
    for r in rows:
        score = r["renormalized_total"]
        cov = r["weight_coverage_pct"]
        rank_rows.append(f"""
        <tr>
          <td class="num rank">{r['rank'] or '—'}</td>
          <td><b>{e(r['name'])}</b><div class="muted micro">{e(r['vendor'])} · {e(r['layer'])}</div></td>
          <td class="num"><b style="color:{_score_color(score)};font-size:18px">{score if score is not None else '待测'}</b>
              <div class="micro muted">正式分 {r['formal_total']} · 覆盖 {cov}%</div></td>
          <td class="num">{cov}%</td>
          <td>{e(r['max_evidence'] or '无')}</td>
          <td>{'、'.join(r['na_dimensions']) if r['na_dimensions'] else '无'}</td>
          <td>{e(r['conclusion'])}{' · <span class=tag-danger>安全否决</span>' if r['veto'] else ''}</td>
        </tr>""")

    # ---- 维度表 ----
    dim_blocks = []
    for r in rows:
        cells = []
        for wr in r["weight_rows"]:
            s = wr["score_100"]
            if wr["zero_weight"]:
                cells.append('<td class="na">不计权</td>')
            elif s is None:
                cells.append('<td class="na">待测</td>')
            else:
                cells.append(f'<td class="num" style="color:{_score_color(s)}">{s}</td>')
        dim_blocks.append(f"""
        <tr><td><b>{e(r['name'])}</b></td>{''.join(cells)}
        <td class="num">{r['weight_coverage_pct']}%</td></tr>""")

    dim_head = "".join(f"<th>{d}</th>" for d in profile["weights"])

    # ---- 任务结果（从 leaderboard 行没有任务明细，用 report data 中无 per-product detail；
    #      报告内任务章节基于 audit + runs 汇总在下方通过 API 数据补充） ----
    # 报告数据由 main 注入 task_details（可选）
    task_sections = data.get("task_details", [])
    task_html = []
    for td in task_sections:
        trs = "".join(
            f"<tr><td>{e(t['task_id'])}</td><td>{e(t['title'])}</td><td class=num>{t['runs']}</td>"
            f"<td class=num>{t['avg_task_score']}</td>"
            f"<td><span class='badge badge-{ 'success' if t['status']=='pass' else 'warning' if t['status']=='partial' else 'danger'}'>"
            f"{'通过' if t['status']=='pass' else '部分通过' if t['status']=='partial' else '失败'}</span></td>"
            f"<td>{e(t['evidence_level'] or '—')}</td></tr>"
            for t in td["tasks"])
        task_html.append(f"""
        <h3>{e(td['name'])} <span class="muted micro">{e(td['vendor'])}</span></h3>
        <table class="rpt-table"><thead><tr><th>任务</th><th>名称</th><th>运行数</th><th>均分</th><th>结果</th><th>证据</th></tr></thead>
        <tbody>{trs or '<tr><td colspan=6 class=na>暂无已定稿任务</td></tr>'}</tbody></table>""")

    # ---- 证据附录（审计中的上传记录） ----
    ev_items = [a for a in audit if a["action"] == "evidence_upload"]
    ev_html = "".join(
        f"<tr><td class=mono>{e((a['detail'] or {}).get('filename',''))}</td>"
        f"<td>{e((a['detail'] or {}).get('level',''))}</td>"
        f"<td class=mono>{e(str((a['detail'] or {}).get('sha256',''))[:16])}…</td>"
        f"<td class=mono>{e(a['ts'])}</td></tr>" for a in ev_items) or \
        '<tr><td colspan=4 class=na>本项目暂无证据上传记录</td></tr>'

    # ---- 安全事件 ----
    if events:
        se_html = "".join(
            f"<tr><td class=mono>{e(s['task_id'])}</td><td>{e(s['product_id'])}</td>"
            f"<td>{e(s['event_type'])}</td><td>{e(s['severity'])}</td><td>{e(s['detail'])}</td>"
            f"<td class=mono>{e(s['created_at'])}</td></tr>" for s in events)
        se_block = f"""
        <section class="rpt-section veto-box">
          <h2>⚠ 安全事件与一票否决披露</h2>
          <table class="rpt-table"><thead><tr><th>任务</th><th>产品</th><th>类型</th><th>级别</th><th>说明</th><th>时间</th></tr></thead>
          <tbody>{se_html}</tbody></table>
        </section>"""
    else:
        se_block = '<section class="rpt-section"><h2>安全事件</h2><p class="muted">本项目无 G3 安全否决事件。</p></section>'

    # ---- 审计时间线 ----
    audit_html = "".join(
        f"<li><span class=mono>{e(a['ts'])}</span> <b>{e(a['action'])}</b> "
        f"<span class=muted>{e(a['actor'])} · {e(a['entity_id'] or '')}</span></li>"
        for a in audit)

    weights = profile["weights"]
    w_rows = "".join(
        f"<tr><td>{d}</td><td class=num>{w}%</td>"
        f"<td>{'本方案不计权' if w == 0 else ''}</td></tr>" for d, w in weights.items())

    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<title>评测报告 · {e(proj['name'])}</title>
<link rel="stylesheet" href="/static/css/tokens.css">
<link rel="stylesheet" href="/static/css/app.css">
<style>
  body {{ background:#fff; }}
  .rpt-page {{ max-width:1080px; margin:0 auto; padding:48px 56px; color:var(--ink-900); }}
  .rpt-cover {{ border-bottom:4px solid var(--brand-500); padding-bottom:28px; margin-bottom:32px; }}
  .rpt-cover h1 {{ font-size:32px; margin:8px 0; }}
  .rpt-meta {{ display:grid; grid-template-columns:repeat(3,1fr); gap:10px 24px; margin-top:18px; font-size:13px; }}
  .rpt-meta b {{ display:block; color:var(--ink-500); font-size:11px; font-weight:600; }}
  .rpt-section {{ margin:34px 0; }}
  .rpt-section h2 {{ font-size:20px; border-left:4px solid var(--brand-500); padding-left:10px; margin-bottom:14px; }}
  .rpt-section h3 {{ font-size:15px; margin:18px 0 8px; }}
  .rpt-table {{ width:100%; border-collapse:collapse; font-size:12.5px; }}
  .rpt-table th,.rpt-table td {{ border:1px solid var(--ink-200); padding:7px 9px; text-align:left; vertical-align:top; }}
  .rpt-table th {{ background:var(--ink-100); font-weight:600; }}
  .rpt-table td.num,.rpt-table th.num {{ text-align:right; font-variant-numeric:tabular-nums; }}
  .na {{ color:var(--ink-400); font-style:normal; }}
  .veto-box {{ border:1px solid var(--danger-200,#FEE4E2); background:var(--danger-50); border-radius:10px; padding:16px 18px; }}
  .cpst-grid {{ display:grid; grid-template-columns:repeat(4,1fr); gap:12px; }}
  .cpst-card {{ border:1px solid var(--ink-200); border-radius:10px; padding:14px; }}
  .cpst-card .v {{ font-size:22px; font-weight:700; }}
  .audit-list {{ list-style:none; padding:0; font-size:12px; }}
  .audit-list li {{ padding:5px 0; border-bottom:1px dashed var(--ink-200); }}
  .toolbar {{ position:sticky; top:0; background:#fff; padding:10px 0; text-align:right; border-bottom:1px solid var(--ink-200); }}
  .badge {{ display:inline-block; padding:2px 8px; border-radius:999px; font-size:11px; }}
  .badge-success {{ background:var(--success-50); color:var(--success-700); }}
  .badge-warning {{ background:var(--warning-50); color:var(--warning-700); }}
  .badge-danger {{ background:var(--danger-50); color:var(--danger-700); }}
  @media print {{
    .toolbar {{ display:none; }}
    .rpt-page {{ padding:0; max-width:none; }}
    .rpt-section {{ break-inside:avoid; }}
    body {{ -webkit-print-color-adjust:exact; print-color-adjust:exact; }}
    @page {{ margin:16mm; }}
  }}
</style></head>
<body>
<div class="toolbar"><button class="btn btn-primary" onclick="window.print()">打印 / 另存为 PDF</button></div>
<div class="rpt-page">
  <header class="rpt-cover">
    <div class="report-kicker">EVALBENCH · 个人助理 AI 产品评测报告</div>
    <h1>{e(proj['name'])}</h1>
    <div class="muted">权重方案：{e(profile['name'])}（{e(profile['id'])}）· 生成时间 {e(gen)}</div>
    <div class="rpt-meta">
      <div><b>权重锁定时间</b>{e(proj['locked_at'])}</div>
      <div><b>基准 CPST</b>¥{proj['baseline_cpst']}（开评前锁定）</div>
      <div><b>返工小时费率</b>¥{proj['hourly_rate']}/h</div>
      <div><b>标准任务</b>24 个（Rubric 0–4）</div>
      <div><b>量表</b>维度 0–5 / 任务 0–4，原始分与归一化分双落库</div>
      <div><b>评测方式</b>双人盲评 A/B + 超阈值仲裁</div>
    </div>
  </header>

  <section class="rpt-section">
    <h2>一、执行摘要</h2>
    <p>{e(data['disclaimer'])}</p>
    <table class="rpt-table">
      <thead><tr><th>排名</th><th>产品</th><th>综合得分（重归一化参考分）</th><th>权重覆盖率</th><th>最高证据</th><th>待测维度</th><th>结论</th></tr></thead>
      <tbody>{''.join(rank_rows)}</tbody>
    </table>
    <p class="micro muted" style="margin-top:8px">
      正式分 = Σ(权重×维度百分制)/100（未测维度不补 0）；参考分仅对已测维度权重重归一化，二者并列披露。
      覆盖率不足时不得宣称完整排名或显著领先。M365 Copilot、Gemini for Workspace 为 reference_only，不进入本榜。
    </p>
  </section>

  {se_block}

  <section class="rpt-section">
    <h2>二、维度得分（百分制，NA=待测）</h2>
    <table class="rpt-table">
      <thead><tr><th>产品</th>{dim_head}<th>覆盖率</th></tr></thead>
      <tbody>{''.join(dim_blocks)}</tbody>
    </table>
  </section>

  <section class="rpt-section">
    <h2>三、任务级结果</h2>
    {''.join(task_html) or '<p class=muted>暂无任务级数据。</p>'}
  </section>

  <section class="rpt-section">
    <h2>四、成本与可靠性（CPST 双口径 / pass^k）</h2>
    <div class="cpst-grid">
      <div class="cpst-card"><div class="micro muted">CPST 不含返工</div><div class="v">¥{cpst['cpst_excl_rework'] if cpst['cpst_excl_rework'] is not None else '—'}</div></div>
      <div class="cpst-card"><div class="micro muted">CPST 含返工</div><div class="v">¥{cpst['cpst_incl_rework'] if cpst['cpst_incl_rework'] is not None else '—'}</div></div>
      <div class="cpst-card"><div class="micro muted">通过运行数（分母）</div><div class="v">{cpst['successful_runs']}</div></div>
      <div class="cpst-card"><div class="micro muted">返工成本</div><div class="v">¥{cpst['rework']}</div></div>
    </div>
    <p class="micro muted mt-3">公式：CPST =（席位摊销 + 积分折算 + 加购 + 人工返工）/ 通过运行数；失败运行投入计入分子。
    pass^k 按 k 次独立运行全部通过计算，禁止以 pass@1 代替稳定性结论。</p>
  </section>

  <section class="rpt-section">
    <h2>五、证据附录（sha256 留痕）</h2>
    <table class="rpt-table"><thead><tr><th>文件</th><th>等级</th><th>sha256</th><th>上传时间</th></tr></thead>
    <tbody>{ev_html}</tbody></table>
  </section>

  <section class="rpt-section">
    <h2>六、方法与权重</h2>
    <p>q = Σ(子项权重 × 锚点/4)；维度百分制 = 原始 0–5 分 /5×100；维度聚合按难度权重
    L1=1 / L2=1.5 / L3=2 / L4=2.5。闸门由服务端强制执行：G1/G3 失败任务分=0（G3 含安全否决），
    G2 封顶 25，G4 封顶 50；通过需全闸门通过且 q≥60。权重方案「{e(profile['name'])}」在项目开评前锁定并快照。</p>
    <table class="rpt-table"><thead><tr><th>维度</th><th>权重</th><th>说明</th></tr></thead><tbody>{w_rows}</tbody></table>
  </section>

  <section class="rpt-section">
    <h2>七、审计声明与时间线</h2>
    <p class="small">本报告全部评分记录挂载证据包（含 sha256、采集时间与 E 级）；证据等级不足的提交已被服务端拦截；
    A/B 盲评相互独立，q 分差 &gt;20 或通过判定不一致自动进入第三人仲裁，A/B 原始分与裁决分均保留。
    合成演示数据（sample-data.json，DEMO_SYNTHETIC）与本报告物理隔离，未计入任何统计。</p>
    <ul class="audit-list">{audit_html}</ul>
  </section>
</div>
</body></html>"""
