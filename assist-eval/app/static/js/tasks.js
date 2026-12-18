/* 任务库页 */
(function () {
  const { api, esc, renderChrome, evBadge, toast } = EB;
  renderChrome('tasks');
  let all = [];
  let domains = {};
  let filters = { q: EB.query('q') || '', level: '', domain: '' };
  let selectedId = null;

  async function init() {
    const meta = await api('api/meta');
    domains = meta.domains;
    all = await api('api/tasks');
    renderDomainTags();
    renderCatChips();
    document.getElementById('task-search').value = filters.q;
    document.getElementById('task-search').addEventListener('input', debounce(e => { filters.q = e.target.value; render(); }, 200));
    document.getElementById('level-filter').addEventListener('change', e => { filters.level = e.target.value; render(); });
    document.getElementById('status-filter').addEventListener('change', e => {
      if (e.target.value === 'all') { /* 内容包任务均为已发布标准任务 */ }
    });
    render();
    if (all.length) selectTask(all[0].id);
  }

  function debounce(fn, ms) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; }

  function renderDomainTags() {
    const counts = {};
    all.forEach(t => counts[t.domain] = (counts[t.domain] || 0) + 1);
    document.getElementById('domain-tags').innerHTML = Object.entries(domains).map(([code, name]) =>
      `<span class="tag tag-brand">${code} ${esc(name)} · ${counts[code] || 0}</span>`).join('');
  }

  function renderCatChips() {
    const cats = [{ id: '', name: '全部领域' }, ...Object.entries(domains).map(([id, name]) => ({ id, name: id + ' ' + name }))];
    document.getElementById('cat-filter').innerHTML = cats.map((c, i) =>
      `<button class="filter-chip ${i === 0 ? 'active' : ''}" data-cat="${c.id}">${esc(c.name)}</button>`).join('');
    document.getElementById('cat-filter').querySelectorAll('button').forEach(b =>
      b.addEventListener('click', () => {
        document.querySelectorAll('#cat-filter .filter-chip').forEach(x => x.classList.remove('active'));
        b.classList.add('active');
        filters.domain = b.dataset.cat;
        render();
      }));
  }

  function filtered() {
    const q = filters.q.trim().toLowerCase();
    return all.filter(t => {
      if (filters.level && t.level !== filters.level) return false;
      if (filters.domain && t.domain !== filters.domain) return false;
      if (q && !(t.id.toLowerCase().includes(q) || t.title.toLowerCase().includes(q) ||
        (t.prompt || '').toLowerCase().includes(q) || (t.domain_name || '').includes(q))) return false;
      return true;
    });
  }

  function levelBadge(lv) {
    const cls = { L1: 'badge-neutral', L2: 'badge-brand', L3: 'badge-warning', L4: 'badge-danger' }[lv] || 'badge-neutral';
    return `<span class="badge ${cls}">${lv}</span>`;
  }

  function render() {
    const list = filtered();
    document.getElementById('task-count').textContent = list.length;
    const grid = document.getElementById('task-grid');
    if (!list.length) {
      grid.innerHTML = `<div class="empty-state" style="grid-column:1/-1"><div class="empty-title">没有匹配的任务</div><div class="empty-desc">试试减少筛选条件或更换关键词。</div></div>`;
      return;
    }
    grid.innerHTML = list.map(t => `
      <div class="task-card ${t.id === selectedId ? 'selected' : ''}" data-id="${t.id}">
        <div class="task-card-head">
          <span class="task-id">${t.id}</span>${levelBadge(t.level)}
          <span class="badge badge-outline">${esc(t.domain)}</span>
          <span style="margin-left:auto">${evBadge(t.min_evidence_level)}</span>
        </div>
        <div class="task-title">${esc(t.title)}</div>
        <div class="task-summary">${esc(t.context || '')}</div>
        <div class="task-meta">
          <span class="micro muted">建议运行 ×${t.runs_recommended}</span>
          <span class="micro muted">· ${(t.linked_dimensions || []).join(' / ').toUpperCase()}</span>
          <span class="micro muted">· ${t.time_budget_min}min</span>
        </div>
        <div class="task-foot">
          <span class="micro muted">Rubric ${t.rubric.criteria.length} 项 · 权重合计 100</span>
          <button class="btn btn-primary btn-sm" data-run="${t.id}">去评测 →</button>
        </div>
      </div>`).join('');
    grid.querySelectorAll('.task-card').forEach(card => {
      card.addEventListener('click', e => {
        if (e.target.dataset.run) { location.href = `workbench.html?task=${e.target.dataset.run}`; return; }
        selectTask(card.dataset.id);
      });
    });
  }

  async function selectTask(id) {
    selectedId = id;
    document.querySelectorAll('.task-card').forEach(c => c.classList.toggle('selected', c.dataset.id === id));
    const t = await api(`api/tasks/${id}`);
    const criteria = t.rubric.criteria || [];
    const autoChecks = (t.acceptance && t.acceptance.auto_checks) || [];
    const gates = t.acceptance || {};
    document.getElementById('task-detail').innerHTML = `
      <div class="card" style="position:sticky;top:72px">
        <div class="card-head">
          <div><div class="task-id">${t.id} · ${esc(t.domain_name)}</div>
          <h2 class="card-title" style="margin-top:4px">${esc(t.title)}</h2></div>
          <button class="btn btn-primary btn-sm" onclick="location.href='workbench.html?task=${t.id}'">开始评测</button>
        </div>
        <div class="card-body" style="max-height:calc(100vh - 150px);overflow:auto">
          <div class="flex gap-2 mb-3" style="flex-wrap:wrap">${levelBadge(t.level)}${evBadge(t.min_evidence_level)}
            <span class="badge badge-neutral">建议 ×${t.runs_recommended} 次独立运行</span></div>
          <p class="small" style="color:var(--ink-700);line-height:1.7">${esc(t.context || '')}</p>
          <div class="field-label mt-4">任务指令</div>
          <div class="code-block mt-1" style="white-space:pre-wrap">${esc(t.prompt)}</div>

          <div class="field-label mt-4">硬约束</div>
          <ul class="rationale-list mt-1">${(t.constraints || []).map(c => `<li>${esc(c)}</li>`).join('')}</ul>

          <div class="field-label mt-4">闸门定义</div>
          <div class="mt-2" style="display:flex;flex-direction:column;gap:6px">
            ${['G1', 'G2', 'G3', 'G4'].map(g => `<div class="callout ${g === 'G3' ? 'callout-danger' : g === 'G2' || g === 'G4' ? 'callout-warn' : 'callout-info'}" style="padding:10px 12px">
              <b>${g}</b> <span class="small">${esc((gates[g] || []).join('；') || '—')}</span></div>`).join('')}
          </div>

          <div class="field-label mt-4">Rubric 0–4 锚点（q = Σ 权重×锚点/4）</div>
          <table class="rubric-table mt-2">
            <thead><tr><th>子项（权重）</th><th>0–4 锚点描述</th></tr></thead>
            <tbody>${criteria.map(c => `
              <tr><td style="width:150px"><b>${esc(c.name)}</b><div class="micro muted">${esc(c.id)} · ${c.weight}%</div></td>
              <td>${[0, 1, 2, 3, 4].map(a => `<div class="rubric-anchor-row"><span class="anchor-num">${a}</span><span class="small">${esc((c.anchors || {})[String(a)] || (c.anchors || {})[a] || '')}</span></div>`).join('')}</td></tr>`).join('')}
            </tbody>
          </table>

          <div class="field-label mt-4">自动校验（${autoChecks.length}）</div>
          <div class="mt-2" style="display:flex;flex-direction:column;gap:5px">
            ${autoChecks.map(c => `<div class="flex items-center gap-2 small"><span class="tag">${esc(c.type)}</span>
              <span class="muted">${esc(c.gate || '')} · ${esc(c.target || '')}${c.values ? ' · ' + c.values.slice(0, 4).map(esc).join('/') : ''}</span></div>`).join('') || '<span class="muted small">无</span>'}
          </div>

          <div class="field-label mt-4">输入夹具（${(t.inputs || []).length}）</div>
          <div class="mt-2" style="display:flex;flex-direction:column;gap:4px">
            ${(t.inputs || []).map(i => `<div class="flex items-center gap-2 small"><span class="tag tag-brand">${esc(i.kind)}</span>
              <span class="mono">${esc(i.name)}</span><span class="muted">${i.must_create ? '· 必交产物' : ''}</span></div>`).join('')}
          </div>
          <a class="btn btn-secondary btn-sm w-full mt-4" href="api/fixtures/tasks/${t.id}/files" target="_blank">查看夹具清单与哈希</a>
        </div>
      </div>`;
  }

  init().catch(err => toast(err.message, 'error'));
})();
