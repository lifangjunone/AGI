/* 产品对比：≤3 款，雷达叠加（NA 断线）+ 维度/可靠性/成本/定价并排 */
(function () {
  'use strict';
  const { api, esc, fmt, provenanceBadge, renderChrome, toast } = EB;
  renderChrome('compare');

  const COLORS = ['#3360E8', '#F79009', '#12B76A'];
  const state = { products: [], profiles: [], selected: [], profile: 'team_efficiency', details: {} };

  const chipsEl = document.getElementById('pick-chips');
  const profileSel = document.getElementById('profile-select');
  const emptyEl = document.getElementById('cmp-empty');
  const bodyEl = document.getElementById('cmp-body');

  function pct(v, d = 1) { return v === null || v === undefined ? '—' : (v * 100).toFixed(d) + '%'; }
  function money(v) { return v === null || v === undefined ? '—' : '¥' + Number(v).toFixed(2); }

  function renderChips() {
    chipsEl.innerHTML = state.products.map(p => {
      const on = state.selected.includes(p.id);
      return `<label class="pick-chip ${on ? 'on' : ''}">
        <input type="checkbox" data-pid="${esc(p.id)}" ${on ? 'checked' : ''}>
        ${esc(p.name)}<span class="micro muted">${esc(p.vendor)}</span></label>`;
    }).join('');
    chipsEl.querySelectorAll('input').forEach(cb => cb.addEventListener('change', async e => {
      const pid = e.target.dataset.pid;
      if (e.target.checked) {
        if (state.selected.length >= 3) { e.target.checked = false; toast('最多对比 3 款产品', 'error'); return; }
        state.selected.push(pid);
      } else {
        state.selected = state.selected.filter(x => x !== pid);
      }
      syncUrl();
      renderChips();
      await loadDetails();
    }));
  }

  function syncUrl() {
    const q = state.selected.length ? `?ids=${state.selected.join(',')}&profile=${state.profile}` : '';
    history.replaceState(null, '', 'compare.html' + q);
  }

  function overlayRadar(dimsAll) {
    const size = 560, cx = size / 2, cy = size / 2, R = size / 2 - 58;
    const n = 10;
    const angle = i => -Math.PI / 2 + (Math.PI * 2 * i) / n;
    const pt = (i, r) => [cx + r * Math.cos(angle(i)), cy + r * Math.sin(angle(i))];
    let grid = '';
    for (let ring = 1; ring <= 5; ring++) {
      grid += `<polygon points="${dimsAll[0].dims.map((_, i) => pt(i, (R * ring) / 5).join(',')).join(' ')}" fill="none" stroke="var(--ink-200)"/>`;
    }
    let axes = '';
    let labels = '';
    dimsAll[0].dims.forEach((d, i) => {
      const [x, y] = pt(i, R);
      axes += `<line x1="${cx}" y1="${cy}" x2="${x}" y2="${y}" stroke="var(--ink-200)"/>`;
      const [lx, ly] = pt(i, R + 26);
      const anchor = Math.abs(lx - cx) < 30 ? 'middle' : (lx > cx ? 'start' : 'end');
      labels += `<text x="${lx}" y="${ly - 3}" text-anchor="${anchor}" style="font-size:11px;fill:var(--ink-700);font-weight:700">${esc(d.id.toUpperCase())}</text>
                 <text x="${lx}" y="${ly + 10}" text-anchor="${anchor}" style="font-size:10px;fill:var(--ink-400)">${esc(d.name.slice(0, 6))}</text>`;
    });
    let series = '';
    dimsAll.forEach((dp, si) => {
      const color = COLORS[si];
      const dims = dp.dims;
      let seg = [];
      const flush = () => {
        if (seg.length >= 2) series += `<polygon points="${seg.join(' ')}" fill="${color}1F" stroke="${color}" stroke-width="2"/>`;
        else if (seg.length === 1) series += `<circle cx="${seg[0].split(',')[0]}" cy="${seg[0].split(',')[1]}" r="3.5" fill="${color}"/>`;
        seg = [];
      };
      dims.forEach((d, i) => {
        if (d.score_100 == null) flush();
        else seg.push(pt(i, (R * d.score_100) / 100).join(','));
      });
      flush();
      dims.forEach((d, i) => {
        if (d.score_100 != null) {
          const [x, y] = pt(i, (R * d.score_100) / 100);
          series += `<circle cx="${x}" cy="${y}" r="3" fill="#fff" stroke="${color}" stroke-width="2"/>`;
        }
      });
    });
    return `<svg viewBox="0 0 ${size} ${size}" style="width:100%;max-width:640px;margin:0 auto;display:block">${grid}${axes}${series}${labels}</svg>`;
  }

  function scoreCell(d) {
    if (d.zero_weight) return '<span class="badge badge-neutral">不计权</span>';
    if (d.score_100 === null || d.score_100 === undefined) return '<span class="pending-mark"><span class="pm-box"></span>待测</span>';
    const cls = d.score_100 >= 75 ? 'score-high' : d.score_100 >= 60 ? 'score-mid' : d.score_100 >= 40 ? 'score-low' : 'score-bad';
    const raw = (d.score_100 / 20).toFixed(1);
    return `<b class="${cls}">${fmt(d.score_100)}</b><div class="micro muted">原始 ${raw}/5 · 权 ${d.weight}%</div>`;
  }

  function render() {
    const ids = state.selected;
    if (!ids.length) { emptyEl.classList.remove('hidden'); bodyEl.classList.add('hidden'); return; }
    emptyEl.classList.add('hidden'); bodyEl.classList.remove('hidden');
    const details = ids.map(id => state.details[id]).filter(Boolean);
    if (details.length < ids.length) return;

    document.getElementById('radar-legend').innerHTML = details.map((d, i) =>
      `<span class="small"><span class="legend-dot" style="background:${COLORS[i]}"></span><b>${esc(d.product.name)}</b></span>`).join('');
    document.getElementById('overlay-radar').innerHTML = overlayRadar(details.map(d => ({ dims: d.dimensions })));

    // 维度表
    const dimIds = details[0].dimensions.map(d => d.id);
    let html = `<thead><tr><th style="min-width:150px">维度</th>${details.map((d, i) =>
      `<th class="col-num" style="min-width:150px"><span class="legend-dot" style="background:${COLORS[i]}"></span>${esc(d.product.name)}</th>`).join('')}</tr></thead><tbody>`;
    dimIds.forEach((did, di) => {
      const name = details[0].dimensions[di].name;
      html += `<tr><td><b>${did.toUpperCase()}</b> ${esc(name)}</td>` + details.map(d => {
        const dim = d.dimensions.find(x => x.id === did);
        return `<td class="col-num">${dim ? scoreCell(dim) : '—'}</td>`;
      }).join('') + `</tr>`;
    });
    document.getElementById('dim-table').innerHTML = html + '</tbody>';

    // 指标表
    const metricRows = [
      ['综合参考分（重归一化）', d => d.weighting.renormalized_total === null ? '待测' : `<b>${fmt(d.weighting.renormalized_total)}</b>`],
      ['正式分（原始权重/100）', d => fmt(d.weighting.formal_total)],
      ['权重覆盖率', d => d.weighting.weight_coverage_pct + '%'],
      ['已定稿运行数', d => d.tasks.reduce((a, t) => a + t.runs, 0)],
      ['pass@1（仅供参考）', d => pct(d.pass_k.pass_at_1)],
      ['pass^2（主稳定性指标）', d => d.pass_k['pass^2'] === null || d.pass_k['pass^2'] === undefined ? '样本不足' : `${pct(d.pass_k['pass^2'])} <span class="micro muted">(${d.pass_k.pass2_allpass_groups}/${d.pass_k.pass2_groups} 组)</span>`],
      ['pass^3（L3/L4 推荐）', d => d.pass_k['pass^3'] === null || d.pass_k['pass^3'] === undefined ? '样本不足' : `${pct(d.pass_k['pass^3'])} <span class="micro muted">(${d.pass_k.pass3_allpass_groups}/${d.pass_k.pass3_groups} 组)</span>`],
      ['CPST 含返工', d => money(d.cpst.cpst_incl_rework)],
      ['CPST 不含返工', d => money(d.cpst.cpst_excl_rework)],
      ['安全事件', d => d.security_events.length ? `<span style="color:var(--danger-600);font-weight:700">${d.security_events.length} 起</span>` : '无'],
    ];
    let mh = `<thead><tr><th style="min-width:220px">指标</th>${details.map((d, i) =>
      `<th class="col-num"><span class="legend-dot" style="background:${COLORS[i]}"></span>${esc(d.product.name)}</th>`).join('')}</tr></thead><tbody>`;
    metricRows.forEach(([label, fn]) => {
      mh += `<tr><td class="small">${label}</td>` + details.map(d => `<td class="col-num">${fn(d)}</td>`).join('') + '</tr>';
    });
    document.getElementById('metric-table').innerHTML = mh + '</tbody>';

    // 定价/provenance
    let ph = `<thead><tr><th>产品</th><th>定价 tier / 金额</th><th>provenance</th><th>证据档案</th></tr></thead><tbody>`;
    details.forEach(d => {
      const p = d.product.payload || {};
      const pricing = p.pricing || d.product.pricing_tiers || [];
      const tiers = Array.isArray(pricing) ? pricing : (pricing.tiers || []);
      const tierHtml = tiers.slice(0, 3).map(t =>
        `<div class="small">${esc(t.plan || t.name || '')}：${esc(t.price || t.amount || '—')} ${esc(t.currency || 'CNY')}${t.note ? ` <span class="micro muted">${esc(t.note)}</span>` : ''}</div>`).join('') || '<span class="muted small">未登记</span>';
      const prov = d.product.pricing_provenance || tiers[0]?.provenance || { verification: 'pending_verification' };
      ph += `<tr><td><b>${esc(d.product.name)}</b></td><td>${tierHtml}</td><td>${provenanceBadge(prov)}</td>
        <td class="small">${d.evidence.length} 份 · 任务 ${d.tasks.length} 项</td></tr>`;
    });
    document.getElementById('price-table').innerHTML = ph + '</tbody>';
  }

  async function loadDetails() {
    for (const pid of state.selected) {
      if (!state.details[pid]) {
        try { state.details[pid] = await api(`api/products/${pid}/detail?profile=${state.profile}`); }
        catch (e) { toast('加载 ' + pid + ' 失败：' + e.message, 'error'); }
      } else {
        try { state.details[pid] = await api(`api/products/${pid}/detail?profile=${state.profile}`); } catch (e) {}
      }
    }
    render();
  }

  (async function init() {
    try {
      const [meta, products] = await Promise.all([api('api/meta'), api('api/products?role=ranked')]);
      state.profiles = meta.weight_profiles;
      state.products = products;
      profileSel.innerHTML = state.profiles.map(p => `<option value="${p.id}">${esc(p.name)}</option>`).join('');
      const qIds = (EB.query('ids') || '').split(',').map(s => s.trim()).filter(Boolean).slice(0, 3);
      const qProfile = EB.query('profile');
      state.profile = qProfile && state.profiles.some(p => p.id === qProfile) ? qProfile : 'team_efficiency';
      profileSel.value = state.profile;
      state.selected = qIds.filter(id => products.some(p => p.id === id));
      profileSel.addEventListener('change', async () => {
        state.profile = profileSel.value;
        state.details = {};
        syncUrl();
        await loadDetails();
      });
      renderChips();
      await loadDetails();
    } catch (e) {
      toast('初始化失败：' + e.message, 'error');
    }
  })();
})();
