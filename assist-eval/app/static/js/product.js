/* 产品详情页 */
(function () {
  const { api, esc, fmt, scoreClass, evBadge, renderChrome, radarSVG, toast, provenanceBadge } = EB;
  renderChrome('product');
  const pid = EB.query('id') || 'qwenwork';
  let profileId = EB.query('profile') || 'team_efficiency';
  let meta = null;

  async function init() {
    meta = await api('api/meta');
    await load();
  }

  async function load() {
    const d = await api(`api/products/${pid}/detail?profile=${profileId}`);
    const p = d.product;
    const payload = p.payload || {};
    const w = d.weighting;
    const dims = d.dimensions;
    const profile = d.profile;
    const score = w.renormalized_total;

    document.getElementById('detail-root').innerHTML = `
      <nav class="breadcrumb"><a href="leaderboard.html">排行榜</a><span class="sep">/</span><span>${esc(p.name)}</span></nav>
      <div class="page-head">
        <div class="ph-main">
          <div class="flex items-center gap-3">
            <span class="prod-logo" style="width:48px;height:48px;flex-basis:48px;font-size:20px;background:var(--brand-50)">${esc(p.name.slice(0, 1))}</span>
            <div>
              <h1 class="page-title">${esc(p.name)} <span class="muted fs-lg">${esc(p.name_en || '')}</span></h1>
              <p class="page-desc" style="margin:2px 0 0">${esc(p.vendor)} · ${esc(payload.category?.layer_name || p.layer)} · ${esc(p.vendor_country)}</p>
            </div>
          </div>
        </div>
        <div class="page-actions">
          <div class="segmented" id="prof-seg">
            ${meta.weight_profiles.map(x => `<button class="${x.id === profileId ? 'active' : ''}" data-id="${x.id}">${esc(x.name.split('（')[0])}</button>`).join('')}
          </div>
          <a class="btn btn-secondary" href="report.html">查看报告</a>
          <a class="btn btn-primary" href="workbench.html?product=${p.id}">发起补测</a>
        </div>
      </div>

      ${d.security_events.length ? `<div class="callout callout-danger mb-5"><b>安全否决事件 ${d.security_events.length} 起</b><br>${esc(d.security_events[0].detail || d.security_events[0].event_type)}（G3）</div>` : ''}

      <div class="stat-grid">
        <div class="stat-card"><div class="stat-label">综合参考分（${esc(profile.name.split('（')[0])}）</div>
          <div class="stat-value ${scoreClass(score)}">${score === null ? '待测' : fmt(score)}</div>
          <div class="stat-foot">正式分 ${fmt(w.formal_total)} · 覆盖 ${fmt(w.weight_coverage_pct, 0)}%</div></div>
        <div class="stat-card"><div class="stat-label">证据覆盖</div><div class="stat-value">${w.measured_weight}<span class="unit">/100 权重</span></div>
          <div class="stat-foot">${d.dimensions.filter(x => x.score_100 != null).length}/10 维已实测</div></div>
        <div class="stat-card"><div class="stat-label">pass^2</div><div class="stat-value">${d.pass_k['pass^2'] == null ? '待测' : (d.pass_k['pass^2'] * 100).toFixed(0) + '%'}</div>
          <div class="stat-foot">pass@1 ${d.pass_k.pass_at_1 == null ? '—' : (d.pass_k.pass_at_1 * 100).toFixed(0) + '%'}（不代表稳定性）</div></div>
        <div class="stat-card"><div class="stat-label">CPST（含返工）</div><div class="stat-value">${d.cpst.cpst_incl_rework == null ? '—' : '¥' + fmt(d.cpst.cpst_incl_rework)}</div>
          <div class="stat-foot">不含返工 ¥${d.cpst.cpst_excl_rework ?? '—'} · ${d.cpst.successful_runs} 个通过运行</div></div>
      </div>

      <div style="display:grid;grid-template-columns:minmax(0,1.15fr) minmax(300px,.85fr);gap:24px;align-items:start" class="detail-grid">
        <section class="card mb-5">
          <div class="card-head"><h2 class="card-title">十维能力雷达</h2>
            <span class="card-sub">待测轴断线并标注，不与 0 分连接</span></div>
          <div class="card-body">
            ${radarSVG(dims)}
            <div class="radar-legend mt-3" style="justify-content:center">
              <span class="radar-legend-item"><span class="lg-swatch" style="background:var(--brand-500)"></span>已测维度</span>
              <span class="radar-legend-item"><span class="lg-swatch" style="background:repeating-linear-gradient(-45deg,#fff,#fff 3px,#D0D5DD 3px,#D0D5DD 6px);border:1px dashed #98A2B3"></span>待测（无 E3/E4）</span>
            </div>
          </div>
        </section>

        <section class="card mb-5">
          <div class="card-head"><h2 class="card-title">定价与来源</h2><span class="card-sub">provenance 强制展示</span></div>
          <div class="card-body" style="padding-top:8px">
            <div class="small muted mb-2">${esc(payload.pricing?.billing_model || '')}</div>
            <table class="rubric-table">
              <tbody>${(payload.pricing?.tiers || []).slice(0, 8).map(t => `
                <tr><td><b>${esc(t.name)}</b><div class="micro muted">${esc(t.billing_cycle || '')}${t.note ? ' · ' + esc(t.note) : ''}</div></td>
                <td class="num" style="white-space:nowrap">${t.price === null || t.price === undefined ? '面议' : t.price + ' ' + esc(t.currency || '')}</td>
                <td>${provenanceBadge(t)}</td></tr>`).join('')}
              </tbody>
            </table>
            <div class="callout callout-warn mt-3" style="padding:10px 12px"><span class="small">媒体价/待核实条目不得作为官方定价或结算依据。价格时点 ${esc(payload.pricing_as_of || '2026-12-16')}。</span></div>
          </div>
        </section>
      </div>

      <section class="card mb-5">
        <div class="card-head"><h2 class="card-title">维度得分与权重贡献</h2>
          <span class="head-actions"><span class="micro muted">方案：${esc(profile.name)}</span></span></div>
        <div class="card-body" style="padding-top:8px;padding-bottom:8px">
          <div class="dim-row" style="font-size:11px;color:var(--ink-500);font-weight:600;border-bottom:1px solid var(--ink-200)">
            <span>维度</span><span>得分（0–100）</span><span class="col-center">权重</span><span class="col-right" style="text-align:right">加权贡献</span>
          </div>
          ${dims.map((dim, i) => {
            const wr = w.rows[i];
            const s = dim.score_100;
            return `<div class="dim-row">
              <span class="dim-name"><span class="dim-id">${dim.id.toUpperCase()}</span>${esc(dim.name)}
                ${dim.veto ? '<span class="badge badge-danger" style="margin-left:6px">否决项</span>' : ''}
                ${dim.zero_weight ? '<span class="badge badge-neutral" style="margin-left:6px">不计权</span>' : ''}</span>
              <span class="dim-track"><i style="width:${s === null ? 0 : s}%;background:${s === null ? 'repeating-linear-gradient(45deg,#fff,#fff 4px,#EAECF0 4px,#EAECF0 8px)' : 'var(--brand-500)'}"></i></span>
              <span class="dim-val ${s === null ? 'faint' : scoreClass(s)}">${s === null ? '待测' : fmt(s, 0)}</span>
              <span class="dim-weight num">${dim.weight}%</span>
              <span class="num small semibold right">${wr.contribution === null ? '—' : wr.contribution}</span>
            </div>`;
          }).join('')}
        </div>
      </section>

      <div class="tabs" data-tabs style="margin-bottom:16px">
        <button class="tab active" data-target="tasks">任务级结果 <span class="tab-count">${d.tasks.length}</span></button>
        <button class="tab" data-target="evidence">E0–E4 证据档案 <span class="tab-count">${d.evidence.length}</span></button>
        <button class="tab" data-target="audit">审计时间线</button>
        <button class="tab" data-target="facts">事实卡 / 来源</button>
      </div>

      <section data-tab-panel="tasks">
        <div class="card"><div class="table-wrap"><table class="data-table">
          <thead><tr><th>任务</th><th>难度</th><th class="col-num">运行</th><th class="col-num">均分</th><th>结果</th><th>最高证据</th><th></th></tr></thead>
          <tbody>${d.tasks.map(t => `
            <tr class="row-link"><td><div class="semibold">${esc(t.task_id)} ${esc(t.title)}</div></td>
            <td><span class="badge badge-outline">${t.level || '—'}</span></td>
            <td class="num">${t.runs}</td><td class="num semibold">${fmt(t.avg_task_score)}</td>
            <td>${t.status === 'pass' ? '<span class="badge badge-success">通过</span>' : t.status === 'partial' ? '<span class="badge badge-warning">部分通过</span>' : '<span class="badge badge-danger">失败</span>'}</td>
            <td>${evBadge(t.evidence_level)}</td>
            <td><a class="btn btn-ghost btn-sm" href="workbench.html?product=${p.id}&task=${t.task_id}">查看/补评</a></td></tr>`).join('') ||
            '<tr><td colspan=7><div class="empty-state"><div class="empty-title">该产品暂无定稿任务结果</div><a class="btn btn-primary btn-sm mt-3" href="workbench.html?product=' + p.id + '">去创建评测</a></div></td></tr>'}
          </tbody></table></div>
        </div>
      </section>

      <section data-tab-panel="evidence" class="hidden">
        <div class="card"><div class="card-head"><h2 class="card-title">证据档案</h2><span class="card-sub">每份文件记录 sha256 与采集时间；证据只读</span></div>
          <div class="card-body" style="display:flex;flex-direction:column;gap:12px">
            ${d.evidence.map(e => `<div class="flex items-center gap-3">
              ${evBadge(e.evidence_level)}
              <div class="grow"><div class="small semibold">${esc(e.filename)}</div>
                <div class="micro muted mono">sha256:${esc((e.sha256 || '').slice(0, 20))}… · ${esc(e.collected_at || '')} · ${e.size_bytes ? (e.size_bytes / 1024).toFixed(1) + ' KB' : ''}</div></div>
              <span class="tag">${esc(e.kind)}</span></div>`).join('') ||
              '<div class="empty-state"><div class="empty-title">暂无证据</div><div class="empty-desc">上传截图 / 录屏 / 导出物后在此归档。</div></div>'}
          </div></div>
      </section>

      <section data-tab-panel="audit" class="hidden">
        <div class="card"><div class="card-body"><div class="timeline">
          ${d.audit.map(a => `<div class="tl-item ${a.action.includes('finalize') || a.action.includes('review') ? 'ok' : ''}">
            <div class="tl-time">${esc(a.ts.slice(5, 16))}</div>
            <div class="tl-text"><b>${esc(a.action)}</b> · ${esc(a.actor)} ${a.detail && a.detail.error ? '· ' + esc(a.detail.error) : ''}</div></div>`).join('') || '<p class="muted small">暂无审计记录</p>'}
        </div></div></div>
      </section>

      <section data-tab-panel="facts" class="hidden">
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:20px">
          <div class="card"><div class="card-head"><h2 class="card-title">公开事实（E0/E1，不支撑表现分）</h2></div>
            <div class="card-body">
              <p class="small" style="line-height:1.8">${esc(p.positioning)}</p>
              <div class="field-label mt-3">入口</div>
              ${(payload.entry_points || []).map(x => `<div class="small flex gap-2 mt-1"><span class="tag">${esc(x.type)}</span><span>${esc(x.detail)} ${x.url ? '<span class="muted mono">' + esc(x.url) + '</span>' : ''}</span></div>`).join('')}
              <div class="field-label mt-3">公开限制</div>
              <ul class="rationale-list">${(payload.public_limits || []).map(x => `<li>${esc(x)}</li>`).join('')}</ul>
            </div></div>
          <div class="card"><div class="card-head"><h2 class="card-title">来源</h2></div>
            <div class="card-body" style="display:flex;flex-direction:column;gap:10px">
              ${(payload.sources || []).map(s => `<div class="small"><div class="semibold">${esc(s.title)}</div>
                <div class="micro muted">${esc(s.publisher)} · <span class="tag">${esc(s.kind)}</span>
                <a href="${esc(s.url)}" target="_blank" rel="noopener" class="mono" style="word-break:break-all">${esc(s.url)}</a></div></div>`).join('')}
            </div></div>
        </div>
      </section>`;

    // tabs
    document.querySelectorAll('[data-tabs] .tab').forEach(tab => tab.addEventListener('click', () => {
      const scope = tab.closest('[data-tabs]');
      scope.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
      tab.classList.add('active');
      const target = tab.dataset.target;
      document.querySelectorAll('[data-tab-panel]').forEach(p => p.classList.toggle('hidden', p.dataset.tabPanel !== target));
    }));
    document.getElementById('prof-seg').querySelectorAll('button').forEach(b =>
      b.addEventListener('click', () => { profileId = b.dataset.id; load(); }));
  }

  init().catch(err => { EB.toast(err.message, 'error'); });
})();
