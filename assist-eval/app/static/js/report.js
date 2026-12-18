/* 报告中心：项目选择、摘要卡片、内嵌服务端渲染的可打印报告 */
(function () {
  'use strict';
  const { api, esc, fmt, renderChrome, toast } = EB;
  renderChrome('report');

  const sel = document.getElementById('project-select');
  const empty = document.getElementById('empty-state');
  const body = document.getElementById('report-body');
  const frame = document.getElementById('report-frame');
  const printBtn = document.getElementById('print-btn');
  const openFull = document.getElementById('open-full');
  const meta = document.getElementById('project-meta');
  let currentPid = null;

  function pct(v) { return v === null || v === undefined ? '—' : (v * 100).toFixed(1) + '%'; }
  function money(v) { return v === null || v === undefined ? '—' : '¥' + Number(v).toFixed(2); }

  function renderCards(data) {
    const p = data.project, lb = data.leaderboard, cpst = data.cpst;
    const finalized = lb.rows.reduce((a, r) => a + r.runs_total, 0);
    const passed = lb.rows.reduce((a, r) => a + r.runs_passed, 0);
    const pk = lb.rows.find(r => r.pass_k && r.pass_k.groups_total)?.pass_k || null;
    const evCount = data.security_events.length;
    const ranked = lb.rows.filter(r => r.renormalized_total != null);
    const top = ranked[0];
    const cards = [
      { label: '权重方案', value: esc(lb.profile.name), sub: p.demo ? '<span class="badge badge-warning">演示项目</span>' : '正式项目 · 权重已锁定' },
      { label: '已定稿运行', value: finalized, sub: `通过 ${passed} · 覆盖率见排名` },
      { label: 'CPST（含返工 / 不含）', value: money(cpst.cpst_incl_rework), sub: `不含返工 ${money(cpst.cpst_excl_rework)} · 分母 ${cpst.successful_runs} 次通过` },
      { label: '安全事件 / 否决', value: evCount, sub: evCount ? '<span style="color:var(--danger-600)">含 G3 安全否决</span>' : '无高危事件' },
    ];
    document.getElementById('sum-cards').innerHTML = cards.map(c => `
      <div class="stat-card">
        <div class="stat-label">${c.label}</div>
        <div class="stat-value" style="font-size:24px">${c.value}</div>
        <div class="stat-foot">${c.sub}</div>
      </div>`).join('');
    if (top) {
      document.getElementById('sum-cards').insertAdjacentHTML('beforeend', `
        <div class="stat-card" style="grid-column:1/-1">
          <div class="stat-label">当前参考分第一（重归一化）</div>
          <div class="stat-value">${esc(top.name)} <span style="font-size:20px;color:var(--brand-600)">${fmt(top.renormalized_total)}</span></div>
          <div class="stat-foot">权重覆盖 ${top.weight_coverage_pct}% · ${esc(top.conclusion)} · pass^2 ${pct(top.pass_k['pass^2'])}${top.pass_k['pass^3'] != null ? ` · pass^3 ${pct(top.pass_k['pass^3'])}` : ''}</div>
        </div>`);
    }
    document.getElementById('report-profile-badge').textContent = lb.profile.name;
    meta.innerHTML = `报告生成于 ${esc(data.generated_at)} · 审计事件 ${data.audit.length} 条`;
  }

  async function loadReport(pid) {
    if (!pid) { body.classList.add('hidden'); empty.classList.remove('hidden'); printBtn.disabled = true; return; }
    currentPid = pid;
    try {
      const data = await api(`api/projects/${pid}/report`);
      empty.classList.add('hidden');
      body.classList.remove('hidden');
      renderCards(data);
      const url = `api/reports/${pid}/html`;
      frame.src = url;
      openFull.href = url;
      printBtn.disabled = false;
    } catch (e) {
      toast('报告加载失败：' + e.message, 'error');
    }
  }

  printBtn.addEventListener('click', () => {
    try { frame.contentWindow.focus(); frame.contentWindow.print(); }
    catch (e) { window.open(openFull.href, '_blank'); }
  });

  (async function init() {
    try {
      const projects = await api('api/projects');
      if (!projects.length) {
        sel.innerHTML = '';
        await loadReport(null);
        return;
      }
      sel.innerHTML = projects.map(p =>
        `<option value="${esc(p.id)}">${esc(p.name)} · ${esc(p.weight_profile_id)}${p.demo ? '（演示）' : ''}</option>`).join('');
      const want = EB.query('pid') || projects[0].id;
      if ([...sel.options].some(o => o.value === want)) sel.value = want;
      sel.addEventListener('change', () => loadReport(sel.value));
      await loadReport(sel.value);
    } catch (e) {
      toast('项目列表加载失败：' + e.message, 'error');
    }
  })();
})();
