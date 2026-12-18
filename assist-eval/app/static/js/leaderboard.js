/* 排行榜页逻辑 */
(function () {
  const { api, esc, fmt, scoreClass, evBadge, renderChrome, toast, weightStack } = EB;
  let profiles = [];
  let current = EB.query('profile') || 'enterprise_compliance';
  let lastData = null;
  const selected = new Set();
  let dimName = {};

  renderChrome('leaderboard');

  async function init() {
    const meta = await api('api/meta');
    profiles = meta.weight_profiles;
    dimName = Object.fromEntries(meta.dimensions.map(d => [d.id, d.name]));
    renderSegments();
    await load();
    document.getElementById('export-csv').addEventListener('click', exportCSV);
    document.getElementById('hide-empty').addEventListener('change', renderRows);
    document.getElementById('compare-go').addEventListener('click', () => {
      if (selected.size < 2) return toast('请至少选择 2 个产品进行对比', 'error');
      location.href = 'compare.html?ids=' + [...selected].join(',');
    });
    document.getElementById('compare-clear').addEventListener('click', () => {
      selected.clear(); updateBar(); renderRows();
    });
  }

  function renderSegments() {
    const seg = document.getElementById('scheme-segmented');
    const icons = {
      enterprise_compliance: '<path d="M3 21h18M5 21V7l8-4v18M19 21V11l-6-4"/>',
      team_efficiency: '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
      individual_experience: '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
      product_benchmark: '<path d="M3 3v18h18"/><rect x="7" y="12" width="3" height="6"/><rect x="12" y="8" width="3" height="10"/><rect x="17" y="4" width="3" height="14"/>',
    };
    seg.innerHTML = profiles.map(p => `
      <button class="${p.id === current ? 'active' : ''}" data-id="${p.id}">
        <svg class="seg-icon" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">${icons[p.id] || ''}</svg>
        ${esc(p.name.split('（')[0])}
      </button>`).join('');
    seg.querySelectorAll('button').forEach(b => b.addEventListener('click', () => {
      current = b.dataset.id;
      seg.querySelectorAll('button').forEach(x => x.classList.toggle('active', x === b));
      load();
    }));
  }

  async function load() {
    const data = await api(`api/leaderboard?profile=${current}`);
    lastData = data;
    const p = data.profile;
    document.getElementById('scheme-desc').innerHTML =
      `<b>${esc(p.name)}</b> · ${esc(p.use_when || '')}${p.na_rule ? '<br><span style="color:var(--warning-700)">⚠ ' + esc(p.na_rule) + '</span>' : ''}`;
    document.getElementById('scheme-badge').textContent = '当前方案：' + p.name;
    document.getElementById('weight-stack').innerHTML = weightStack(p.weights);
    document.getElementById('weight-list').innerHTML = Object.entries(p.weights).map(([id, w]) => `
      <div class="flex items-center justify-between small">
        <span class="muted">${id.toUpperCase()} ${esc(dimName[id] || '')}</span>
        <b class="num ${w === 0 ? 'faint' : ''}">${w}%${w === 0 ? '（不计权）' : ''}</b>
      </div>`).join('');
    document.getElementById('updated-at').textContent = '计算时间 ' + data.generated_at.replace('T', ' ').slice(0, 19);
    renderStats(data);
    renderRows();
    renderRefs();
  }

  function renderStats(data) {
    const rows = data.rows;
    const measured = rows.filter(r => r.renormalized_total !== null);
    const avgCov = rows.length ? (rows.reduce((a, r) => a + r.weight_coverage_pct, 0) / rows.length).toFixed(0) : 0;
    const totalRuns = rows.reduce((a, r) => a + r.runs_total, 0);
    const veto = rows.filter(r => r.veto).length;
    document.getElementById('stat-grid').innerHTML = `
      <div class="stat-card"><div class="stat-label">参评产品</div><div class="stat-value">6<span class="unit">款</span></div>
        <div class="stat-foot"><span class="badge badge-neutral">另有 2 款参照</span></div></div>
      <div class="stat-card"><div class="stat-label">标准任务</div><div class="stat-value">24<span class="unit">个</span></div>
        <div class="stat-foot">L1–L4 · Rubric 0–4 · 双盲</div></div>
      <div class="stat-card"><div class="stat-label">已定稿运行</div><div class="stat-value">${totalRuns}<span class="unit">次</span></div>
        <div class="stat-foot">${measured.length} 款产品已有实测维度</div></div>
      <div class="stat-card"><div class="stat-label">平均权重覆盖率</div><div class="stat-value">${avgCov}<span class="unit">%</span></div>
        <div class="stat-foot">${veto ? `<span class="badge badge-danger">${veto} 款安全否决</span>` : '无安全否决事件'}</div></div>`;
  }

  function renderRows() {
    if (!lastData) return;
    const hideEmpty = document.getElementById('hide-empty').checked;
    const tbody = document.getElementById('lb-tbody');
    let rows = lastData.rows;
    if (hideEmpty) rows = rows.filter(r => r.renormalized_total !== null);
    if (!rows.length) {
      tbody.innerHTML = `<tr><td colspan="8"><div class="empty-state" style="padding:40px">
        <div class="empty-title">暂无已定稿评测结果</div>
        <div class="empty-desc">所有产品维度均为「待测」。请前往工作台创建评测、上传 E3/E4 证据并完成双人盲评。</div>
        <a class="btn btn-primary btn-sm mt-3" href="workbench.html">进入评测工作台</a></div></td></tr>`;
      return;
    }
    tbody.innerHTML = rows.map(r => {
      const checked = selected.has(r.product_id) ? 'checked' : '';
      const score = r.renormalized_total;
      const covColor = r.weight_coverage_pct >= 80 ? 'var(--success-600)' : r.weight_coverage_pct >= 40 ? 'var(--warning-600)' : 'var(--danger-600)';
      const naText = r.na_dimensions.length
        ? r.na_dimensions.slice(0, 4).map(d => `<span class="tag">${d.toUpperCase()}</span>`).join(' ') + (r.na_dimensions.length > 4 ? ` <span class="micro muted">+${r.na_dimensions.length - 4}</span>` : '')
        : '<span class="micro" style="color:var(--success-700)">全部已测</span>';
      return `
      <tr>
        <td class="col-center"><input type="checkbox" class="cmp-check" data-id="${r.product_id}" ${checked} ${r.role !== 'ranked' ? 'disabled' : ''}></td>
        <td>${r.rank ? `<span class="rank-badge rank-${r.rank <= 3 ? r.rank : 'other'}">${r.rank}</span>` : '<span class="pending-mark"><span class="pm-box"></span></span>'}</td>
        <td>
          <div class="prod-cell">
            <span class="prod-logo" style="background:var(--brand-50)">${esc(r.name.slice(0, 1))}</span>
            <span><a class="prod-name" href="product.html?id=${r.product_id}&profile=${current}">${esc(r.name)}</a>
            <span class="prod-vendor">${esc(r.vendor)} · ${esc(r.layer)} 类</span></span>
          </div>
          ${r.veto ? '<span class="badge badge-danger mt-1">安全否决 G3</span>' : ''}
        </td>
        <td>
          ${score === null
            ? '<span class="pending-mark"><span class="pm-box"></span>待测（无 E3/E4 证据）</span>'
            : `<div class="flex items-center gap-2"><span class="score-num ${scoreClass(score)}" style="font-size:24px">${fmt(score)}</span>
               <span class="micro muted">正式 ${fmt(r.formal_total)}</span></div>
               <div class="score-bar mt-1" style="width:150px"><i style="width:${score}%;background:${score >= 60 ? 'var(--brand-500)' : 'var(--warning-500)'}"></i></div>`}
        </td>
        <td><b class="num" style="color:${covColor}">${fmt(r.weight_coverage_pct, 0)}%</b>
          <div class="micro muted">${r.measured_count}/10 维</div></td>
        <td>${evBadge(r.max_evidence)}</td>
        <td><div style="display:flex;gap:4px;flex-wrap:wrap">${naText}</div></td>
        <td class="col-center"><a class="btn btn-ghost btn-sm" href="product.html?id=${r.product_id}&profile=${current}">详情</a></td>
      </tr>`;
    }).join('');
    tbody.querySelectorAll('.cmp-check').forEach(cb => cb.addEventListener('change', e => {
      const id = e.target.dataset.id;
      if (e.target.checked) {
        if (selected.size >= 3) { e.target.checked = false; return toast('最多对比 3 个产品', 'error'); }
        selected.add(id);
      } else selected.delete(id);
      updateBar();
    }));
  }

  function updateBar() {
    const bar = document.getElementById('compare-bar');
    document.getElementById('compare-count').textContent = selected.size;
    bar.classList.toggle('hidden', selected.size === 0);
  }

  function renderRefs() {
    api('api/products?role=reference_only').then(ps => {
      document.getElementById('ref-tbody').innerHTML = ps.map(p => {
        const tiers = p.payload.pricing?.tiers || [];
        const official = tiers.filter(t => String(t.verification).startsWith('official'));
        const media = tiers.filter(t => t.verification === 'media_unverified');
        return `<tr>
          <td><div class="semibold">${esc(p.name)}</div><div class="micro muted">${esc(p.name_en || '')}</div></td>
          <td>${esc(p.vendor)}</td><td><span class="tag">${esc(p.payload.category?.layer_name || '套件绑定')}</span></td>
          <td>${official.length ? `<span class="small">官方价 ${official[0].price ?? '—'} ${esc(official[0].currency)}${official[0].billing_cycle ? '/' + esc(official[0].billing_cycle) : ''}</span>` : '<span class="muted">无官方价</span>'}
              ${media.length ? `<div class="mt-1"><span class="badge badge-warning">媒体价 ${media[0].price ?? '—'} ${esc(media[0].currency)}·未核实</span></div>` : ''}</td>
          <td><span class="badge badge-neutral">仅事实卡 / 不进榜</span></td>
        </tr>`;
      }).join('');
    });
  }

  function exportCSV() {
    if (!lastData) return;
    const head = ['rank', 'product_id', 'name', 'vendor', 'renormalized_total', 'formal_total', 'coverage_pct', 'measured_dims', 'na_dims', 'max_evidence', 'veto', 'conclusion'];
    const lines = [head.join(',')];
    lastData.rows.forEach(r => lines.push([r.rank ?? '', r.product_id, `"${r.name}"`, `"${r.vendor}"`, r.renormalized_total ?? '', r.formal_total, r.weight_coverage_pct, r.measured_dimensions.join('|'), r.na_dimensions.join('|'), r.max_evidence || '', r.veto, `"${r.conclusion}"`].join(',')));
    const blob = new Blob(['\ufeff' + lines.join('\n')], { type: 'text/csv;charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = `leaderboard_${current}.csv`; a.click();
    toast('CSV 已导出', 'ok');
  }

  init().catch(err => toast(err.message, 'error'));
})();
