/* 隔离样例数据页：独立库 /api/sample/*，强制合成水印，声明 rollup 对照 */
(function () {
  'use strict';
  const { api, esc, fmt, renderChrome, evBadge, toast } = EB;
  renderChrome('sample', { sample: true });

  const profileSel = document.getElementById('profile-select');

  function pct(v) { return v === null || v === undefined ? '—' : (v * 100).toFixed(0) + '%'; }

  async function load(profile) {
    try {
      const [lb, runs, meta] = await Promise.all([
        api(`api/sample/leaderboard?profile=${profile}`),
        api('api/sample/runs'),
        api('api/meta'),
      ]);
      document.getElementById('banner-title').textContent = lb.watermark || '演示合成数据 · 非真实评测结果';
      profileSel.innerHTML = meta.weight_profiles.map(p =>
        `<option value="${p.id}" ${p.id === profile ? 'selected' : ''}>${esc(p.name)}</option>`).join('');

      const finalized = lb.rows.reduce((a, r) => a + r.runs_total, 0);
      document.getElementById('stat-grid').innerHTML = [
        { l: '样例产品', v: lb.rows.length, s: '全部 is_sample=1' },
        { l: '样例运行', v: runs.length, s: `已定稿进入聚合 ${finalized}` },
        { l: '数据分类', v: '合成', s: 'synthetic / demo' },
        { l: '物理隔离', v: '独立库', s: 'evalbench_sample.db' },
      ].map(c => `<div class="stat-card"><div class="stat-label">${c.l}</div><div class="stat-value">${c.v}</div><div class="stat-foot">${c.s}</div></div>`).join('');

      document.getElementById('lb-tbody').innerHTML = lb.rows.map(r => `
        <tr>
          <td>${r.rank ? `<span class="rank-badge r${r.rank}">${r.rank}</span>` : '—'}</td>
          <td><b>${esc(r.name)}</b><div class="micro muted">${esc(r.vendor)}</div></td>
          <td class="num"><b>${r.renormalized_total === null ? '待测' : fmt(r.renormalized_total)}</b></td>
          <td class="num">${r.weight_coverage_pct}%</td>
          <td class="num">${r.runs_total}</td>
          <td class="num">${pct(r.pass_k['pass^2'])}</td>
          <td>${esc(r.conclusion)}${r.veto ? ' · <span style="color:var(--danger-600)">安全否决</span>' : ''}</td>
        </tr>`).join('');

      const roll = lb.sample_rollup_declared || {};
      const rows = roll.scorecard_rows || [];
      document.getElementById('rollup-tbody').innerHTML = rows.map(s => `
        <tr>
          <td class="mono">${esc(s.product_id)}</td>
          <td class="num">${fmt(s.total_100)}</td>
          <td class="num">${pct(s.pass2)}</td>
          <td class="small">${esc(s.conclusion || '')} · CPST ¥${fmt(s.cpst_incl_rework, 2)} · ${esc(s.evidence_level || '')}${s.veto ? ' · 否决' : ''}</td>
        </tr>`).join('') || '<tr><td colspan="4" class="muted">无声明 rollup</td></tr>';

      document.getElementById('runs-tbody').innerHTML = runs.map(r => `
        <tr>
          <td class="mono small">${esc(r.id || r.run_id)}</td>
          <td>${esc(r.product_id)}</td>
          <td class="mono">${esc(r.task_id)}</td>
          <td class="num">${r.run_index ?? '—'}</td>
          <td class="num">${r.final_q ?? r.q ?? '—'}</td>
          <td class="num">${r.task_score ?? '—'}</td>
          <td><span class="badge ${r.status === 'finalized' ? 'badge-success' : 'badge-neutral'}">${esc(r.status || '')}</span></td>
        </tr>`).join('');
    } catch (e) {
      toast('样例数据加载失败：' + e.message, 'error');
    }
  }

  profileSel.addEventListener('change', () => load(profileSel.value));
  load('team_efficiency');
})();
