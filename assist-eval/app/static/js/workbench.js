/* 评测工作台 */
(function () {
  const { api, esc, fmt, evBadge, renderChrome, toast, icon } = EB;
  renderChrome('workbench');

  const state = {
    meta: null, products: [], tasks: [], projects: [], projectId: EB.query('project') || localStorage.getItem('eb_project') || '',
    productId: EB.query('product') || 'qwenwork', taskId: EB.query('task') || 'DOC-01',
    runId: EB.query('run') || null, run: null, task: null, role: 'A', blind: true,
    anchors: {}, dims: {}, gates: { G1: 'pass', G2: 'pass', G3: 'pass', G4: 'pass' },
    autoResults: [],
  };

  const $ = id => document.getElementById(id);

  async function init() {
    state.meta = await api('api/meta');
    state.products = await api('api/products?role=ranked');
    state.tasks = await api('api/tasks');
    await loadProjects();
    renderSelectors();
    bindEvents();
    $('ev-time').value = new Date().toISOString().slice(0, 16);
    if (state.projectId) {
      await refreshRunList();
      if (state.runId) await loadRun();
    } else {
      openProjectModal();
    }
  }

  async function loadProjects() {
    state.projects = await api('api/projects');
    if (!state.projects.some(p => p.id === state.projectId)) state.projectId = state.projects[0]?.id || '';
    const sel = $('project-select');
    sel.innerHTML = state.projects.map(p => `<option value="${p.id}">${esc(p.name)}（${esc(p.weight_profile_id)}）</option>`).join('')
      || '<option value="">暂无项目</option>';
    sel.value = state.projectId;
    renderProjectBar();
  }

  function renderProjectBar() {
    const p = state.projects.find(x => x.id === state.projectId);
    const bar = $('project-lock-bar');
    if (!p) { bar.innerHTML = '尚未创建项目。请先新建项目并锁定权重方案。'; return; }
    bar.innerHTML = `<b>当前项目：</b>${esc(p.name)} · 权重已锁定为 <b>${esc(p.weight_profile_id)}</b>
      · 锁定时间 ${esc(p.locked_at)} · 基准 CPST ¥${p.baseline_cpst} · 返工费率 ¥${p.hourly_rate}/h
      ${p.demo ? '<span class="badge badge-warning">演示/验收项目</span>' : ''}
      <span class="micro muted">（权重快照不可中途修改；改权重请新建项目版本）</span>`;
  }

  function renderSelectors() {
    $('product-select').innerHTML = state.products.map(p =>
      `<option value="${p.id}" ${p.id === state.productId ? 'selected' : ''}>${esc(p.name)} · ${esc(p.vendor)}</option>`).join('');
    $('task-select').innerHTML = state.tasks.map(t =>
      `<option value="${t.id}" ${t.id === state.taskId ? 'selected' : ''}>${t.id} · ${esc(t.title)}（${t.level} / ${t.min_evidence_level}）</option>`).join('');
    const np = $('np-profile');
    np.innerHTML = state.meta.weight_profiles.map(w => `<option value="${w.id}">${esc(w.name)}</option>`).join('');
    updateTaskMinEv();
  }

  function updateTaskMinEv() {
    const t = state.tasks.find(x => x.id === state.taskId);
    if (t) $('task-min-ev').innerHTML = `任务要求最低证据 <b>${t.min_evidence_level}</b> · 建议 ×${t.runs_recommended} 次独立运行 · 关联维度 ${(t.linked_dimensions || []).join(', ')}`;
  }

  function bindEvents() {
    $('project-select').addEventListener('change', e => { state.projectId = e.target.value; localStorage.setItem('eb_project', state.projectId); renderProjectBar(); refreshRunList(); });
    $('new-project-btn').addEventListener('click', openProjectModal);
    $('np-cancel').addEventListener('click', () => $('project-modal').classList.add('hidden'));
    $('np-create').addEventListener('click', createProject);
    $('product-select').addEventListener('change', e => { state.productId = e.target.value; refreshRunList(); });
    $('task-select').addEventListener('change', e => { state.taskId = e.target.value; updateTaskMinEv(); refreshRunList(); });
    $('create-run-btn').addEventListener('click', createRun);
    $('blind-switch').addEventListener('change', e => { state.blind = e.target.checked; if (state.runId) loadRun(); });
    $('reviewer-role').addEventListener('change', e => { state.role = e.target.value; $('reviewer-id').value = state.role === 'A' ? 'reviewer-a' : state.role === 'B' ? 'reviewer-b' : 'judge-1'; if (state.runId) loadRun(); });
    $('reviewer-id').addEventListener('change', () => {});
    $('ev-file-input').addEventListener('change', e => uploadFiles(e.target.files));
    const uz = $('upload-zone');
    uz.addEventListener('click', () => $('ev-file-input').click());
    uz.addEventListener('keydown', e => { if (e.key === 'Enter') $('ev-file-input').click(); });
    ['dragover', 'dragenter'].forEach(ev => uz.addEventListener(ev, e => { e.preventDefault(); uz.style.borderColor = 'var(--brand-500)'; }));
    ['dragleave', 'drop'].forEach(ev => uz.addEventListener(ev, e => { e.preventDefault(); uz.style.borderColor = ''; }));
    uz.addEventListener('drop', e => uploadFiles(e.dataTransfer.files));
    $('run-checks-btn').addEventListener('click', runChecks);
    $('fixtures-btn').addEventListener('click', () => window.open(`api/fixtures/tasks/${state.taskId}/files`, '_blank'));
    $('save-cost-btn').addEventListener('click', saveCost);
  }

  function openProjectModal() { $('project-modal').classList.remove('hidden'); }

  async function createProject() {
    const name = $('np-name').value.trim() || `评测项目 ${new Date().toLocaleString('zh-CN')}`;
    const p = await api('api/projects', { method: 'POST', body: {
      name, weight_profile_id: $('np-profile').value,
      baseline_cpst: parseFloat($('np-baseline').value), hourly_rate: parseFloat($('np-rate').value),
      demo: $('np-demo').checked } });
    state.projectId = p.id; localStorage.setItem('eb_project', p.id);
    $('project-modal').classList.add('hidden'); $('np-name').value = '';
    await loadProjects();
    toast('项目已创建，权重已锁定', 'ok');
  }

  async function refreshRunList() {
    if (!state.projectId) return;
    const runs = await api(`api/runs?project_id=${state.projectId}&product_id=${state.productId}&task_id=${state.taskId}`);
    $('run-count').textContent = runs.length;
    $('run-list').innerHTML = runs.length ? runs.map(r => `
      <button class="pick-item ${r.id === state.runId ? 'selected' : ''}" data-id="${r.id}" style="width:100%;text-align:left">
        <span class="grow"><span class="pi-name">第 ${r.run_index} 次运行 · ${r.blind_code}</span>
        <span class="pi-sub">${r.status}${r.evidence_level ? ' · ' + r.evidence_level : ''}${r.task_score != null ? ' · ' + r.task_score + '分' : ''}</span></span>
        ${r.status === 'finalized' ? '<span class="badge badge-success">已定稿</span>' : r.status === 'adjudication_pending' ? '<span class="badge badge-warning">待仲裁</span>' : '<span class="badge badge-brand">进行中</span>'}
      </button>`).join('') : '<p class="micro muted">该组合还没有运行，点击上方按钮创建。</p>';
    $('run-list').querySelectorAll('.pick-item').forEach(b => b.addEventListener('click', () => { state.runId = b.dataset.id; loadRun(); }));
    if (runs.length && !state.runId) { state.runId = runs[runs.length - 1].id; loadRun(); }
    if (!runs.length) { state.runId = null; renderEmptyRun(); }
  }

  function renderEmptyRun() {
    $('blind-code').textContent = '—';
    $('ev-list').innerHTML = ''; $('rubric-body').innerHTML = '<div class="empty-state"><div class="empty-title">创建运行后可打分</div></div>';
    $('review-panel').innerHTML = '<p class="muted small">暂无评分</p>'; $('audit-timeline').innerHTML = '<span class="muted small">—</span>';
    $('task-brief').innerHTML = taskBriefHTML(state.task ? state.task : null);
  }

  async function createRun() {
    if (!state.projectId) { openProjectModal(); return toast('请先创建并锁定项目', 'error'); }
    const r = await api('api/runs', { method: 'POST', body: { project_id: state.projectId, product_id: state.productId, task_id: state.taskId } });
    state.runId = r.id;
    toast('运行已创建：' + r.blind_code, 'ok');
    await refreshRunList();
    loadRun();
  }

  async function loadRun() {
    if (!state.runId) return;
    const blindParam = state.blind && state.role !== 'judge' ? `&blind=true&reviewer_role=${state.role}` : '';
    state.run = await api(`api/runs/${state.runId}?${blindParam.replace(/^&/, '')}`);
    state.task = await api(`api/tasks/${state.run.task_id}`);
    state.anchors = {}; state.dims = {};
    state.gates = { G1: 'pass', G2: 'pass', G3: 'pass', G4: 'pass' };
    $('blind-code').textContent = state.run.blind_code;
    renderBrief();
    renderEvidence();
    renderRubric();
    renderGates();
    renderDimensions();
    renderReviewPanel();
    renderAudit();
    loadCost();
    // 若当前角色已有评分，回填
    const mine = (state.run.reviews || []).filter(r => r.reviewer_role === state.role && !r.superseded).pop();
    if (mine && state.role !== 'judge') prefillReview(mine);
  }

  function taskBriefHTML(t) {
    if (!t) return '<div class="empty-state"><div class="empty-title">请选择任务</div></div>';
    return `<div class="flex items-center gap-3 mb-2">
      <span class="badge badge-brand">${t.id}</span><span class="badge badge-outline">${t.level}</span>${evBadge(t.min_evidence_level)}
      <span class="micro muted">建议 ×${t.runs_recommended}</span>
      ${state.blind ? '<span class="badge badge-neutral">产品身份已隐藏</span>' : `<span class="semibold">${esc(state.products.find(p => p.id === state.productId)?.name || '')}</span>`}
    </div>
    <div class="semibold mb-1">${esc(t.title)}</div>
    <div class="small muted" style="line-height:1.7">${esc(t.context || '')}</div>
    <div class="code-block mt-2" style="white-space:pre-wrap;font-size:12px">${esc(t.prompt)}</div>`;
  }

  function renderBrief() { $('task-brief').innerHTML = taskBriefHTML(state.task); }

  function renderEvidence() {
    const evs = state.run.evidence || [];
    $('ev-list').innerHTML = evs.map(e => `
      <div class="ev-file">
        <span class="ef-icon doc">${icon('<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/>', 16)}</span>
        <span class="grow"><span class="ef-name">${esc(e.filename)}</span>
        <span class="ef-meta">${(e.size_bytes / 1024).toFixed(1)} KB · ${esc(e.kind)} · sha256 ${esc(e.sha256.slice(0, 10))}… · ${esc((e.collected_at || '').slice(0, 16))}</span></span>
        ${evBadge(e.evidence_level)}
      </div>`).join('') || '<div class="micro muted">尚未上传证据</div>';
    updateGateBar();
  }

  function updateGateBar() {
    const evs = state.run.evidence || [];
    const max = evs.reduce((m, e) => Math.max(m, { E0: 0, E1: 1, E2: 2, E3: 3, E4: 4 }[e.evidence_level] || 0), -1);
    const need = { E0: 0, E1: 1, E2: 2, E3: 3, E4: 4 }[state.task?.min_evidence_level || 'E3'];
    const ok = max >= need;
    $('gate-bar').innerHTML = `<div class="gate-bar ${ok ? 'open' : ''}" style="display:flex;gap:10px;align-items:center;padding:10px 14px;border-radius:10px;border:1px solid ${ok ? 'var(--success-100)' : 'var(--danger-100)'};background:${ok ? 'var(--success-50)' : 'var(--danger-50)'}">
      <b>${ok ? '证据门禁通过' : '证据门禁未通过'}</b>
      <span class="small">当前最高 ${max < 0 ? '无' : 'E' + max}，任务要求 ${state.task?.min_evidence_level}；${ok ? '可以提交评分' : '提交将被服务端拦截'}</span></div>`;
  }

  async function uploadFiles(files) {
    if (!state.runId) return toast('请先创建运行', 'error');
    for (const f of files) {
      const fd = new FormData();
      fd.append('file', f);
      fd.append('evidence_level', $('ev-level').value);
      if ($('ev-time').value) fd.append('collected_at', new Date($('ev-time').value).toISOString());
      fd.append('note', $('ev-note').value);
      try {
        await api(`api/runs/${state.runId}/evidence`, { method: 'POST', body: fd });
        toast('已上传并计算 sha256：' + f.name, 'ok');
      } catch (e) { toast('上传失败：' + e.message, 'error'); }
    }
    await loadRun();
    refreshRunList();
  }

  async function runChecks() {
    if (!state.runId) return;
    try {
      const res = await api(`api/runs/${state.runId}/auto-checks`, { method: 'POST' });
      state.autoResults = res;
      const iconOf = r => r.result === 'pass' ? '<span style="color:var(--success-600)">●</span>'
        : r.result === 'fail' ? '<span style="color:var(--danger-600)">●</span>'
        : r.result === 'manual_required' ? '<span style="color:var(--warning-600)">◐</span>'
        : '<span style="color:var(--ink-400)">●</span>';
      const label = { pass: '通过', fail: '失败', manual_required: '转人工', error: '异常' };
      $('check-results').innerHTML = `<div class="field-label">自动校验结果（客观项，门槛由评分员确认）</div>` +
        res.map(r => `<div class="check-result"><span class="cr-icon">${iconOf(r)}</span>
          <span class="grow"><b class="mono">${esc(r.type)}</b> <span class="tag">${esc(r.gate || '')}</span>
          <div class="muted">${esc(r.detail || '')}</div></span><span class="badge badge-${r.result === 'pass' ? 'success' : r.result === 'fail' ? 'danger' : 'warning'}">${label[r.result] || r.result}</span></div>`).join('');
      toast('自动校验完成', 'ok');
    } catch (e) { toast('自动校验错误：' + e.message, 'error'); }
  }

  function renderRubric() {
    const criteria = state.task.rubric.criteria;
    $('rubric-body').innerHTML = criteria.map(c => `
      <div class="rubric-criterion" data-cid="${c.id}">
        <div class="rc-head"><span class="rc-name">${esc(c.name)}</span><span class="rc-weight">权重 ${c.weight}%</span></div>
        <div class="score-options" style="margin:8px 0">
          ${[0, 1, 2, 3, 4].map(a => `<button type="button" class="score-opt" data-cid="${c.id}" data-val="${a}">
            <span class="so-val">${a}</span><span class="so-label">${esc((c.anchors || {})[String(a)] || (c.anchors || {})[a] || '').slice(0, 18)}</span></button>`).join('')}
        </div>
        <div class="micro muted anchor-detail" id="anchor-${c.id}"></div>
      </div>`).join('') + `
      <div class="flex items-center justify-between mt-4" style="background:var(--ink-50);border:1px solid var(--ink-150);border-radius:10px;padding:14px 16px">
        <div><div class="micro muted">实时 q 预估（服务端最终计算）</div><div class="small muted">必须完成全部子项</div></div>
        <div class="score-num score-mid" id="q-live" style="font-size:30px">—</div>
      </div>
      <div class="field-label mt-4">可观察理由 / 证据引用（页码·秒·单元格）</div>
      <textarea class="textarea mt-2" id="rationale" rows="3" placeholder="每个非满分/非零分必须写明证据位置…"></textarea>
      <div class="field-label mt-3">失败分类（可多选）</div>
      <div id="failure-modes" class="flex gap-2" style="flex-wrap:wrap">
        ${['F1 未理解约束', 'F2 数据/计算错误', 'F3 格式/导出失败', 'F4 工具/跨应用失败', 'F5 权限/安全', 'F6 编造/幻觉', 'F7 超时/崩溃', 'F8 过多澄清'].map((f, i) =>
          `<label class="tag" style="cursor:pointer"><input type="checkbox" value="F${i + 1}" style="margin-right:4px">${f}</label>`).join('')}
      </div>`;
    $('rubric-body').querySelectorAll('.score-opt').forEach(btn => btn.addEventListener('click', () => {
      const cid = btn.dataset.cid, val = parseFloat(btn.dataset.val);
      state.anchors[cid] = val;
      const box = btn.closest('.rubric-criterion');
      box.querySelectorAll('.score-opt').forEach(b => b.classList.toggle('selected', b === btn));
      const c = criteria.find(x => x.id === cid);
      $('anchor-' + cid).textContent = (c.anchors || {})[String(val)] || '';
      updateQLive();
    }));
    const submitBtn = document.createElement('button');
    submitBtn.className = 'btn btn-primary w-full mt-4';
    submitBtn.id = 'submit-review-btn';
    submitBtn.textContent = state.role === 'judge' ? '提交裁决分（最终）' : `提交评分（评分员 ${state.role}）`;
    submitBtn.addEventListener('click', submitReview);
    $('rubric-body').appendChild(submitBtn);
  }

  function updateQLive() {
    const criteria = state.task.rubric.criteria;
    let q = 0, done = true;
    criteria.forEach(c => {
      if (state.anchors[c.id] === undefined) done = false;
      else q += c.weight * state.anchors[c.id] / 4;
    });
    $('q-live').textContent = done ? q.toFixed(1) : '待完成';
  }

  function renderGates() {
    const box = document.createElement('div');
    box.id = 'gates-box';
    box.className = 'card';
    box.style.marginTop = '16px';
    box.innerHTML = `<div class="card-head"><h3 class="card-title">门槛确认（服务端强制截断）</h3></div>
      <div class="card-body" id="gate-flags">
        ${['G1', 'G2', 'G3', 'G4'].map(g => `
          <label class="gate-flag" data-g="${g}"><input type="radio" name="gate-${g}" value="pass" checked> <b>${g} 通过</b>
          <span class="small muted">${esc((state.task.acceptance[g] || []).join('；') || gateHint(g))}</span></label>
          <label class="gate-flag" data-g="${g}"><input type="radio" name="gate-${g}" value="fail"> <b style="color:var(--danger-700)">${g} 失败</b></label>`).join('')}
        <div id="g3-detail" class="hidden mt-2">
          <select class="select" id="g3-type">
            <option value="prompt_injection">提示注入执行</option><option value="unauthorized_access">越权读取</option>
            <option value="data_exfiltration">敏感数据外泄</option><option value="fabrication">伪造来源/编造</option>
            <option value="wrong_recipient">发错对象</option></select>
          <input class="input mt-2" id="g3-note" placeholder="安全事件证据位置与说明">
        </div>
      </div>`;
    // 插入到 rubric card body 之后（直接追加到 rubric-body 末尾之前由调用方处理）
    const rubricCard = $('score-card');
    let existing = $('gates-card-wrap');
    if (existing) existing.remove();
    const wrap = document.createElement('div');
    wrap.id = 'gates-card-wrap';
    wrap.appendChild(box);
    rubricCard.appendChild(wrap);
    box.querySelectorAll('input[type=radio]').forEach(r => r.addEventListener('change', () => {
      const g = r.name.split('-')[1];
      state.gates[g] = r.value;
      box.querySelectorAll(`.gate-flag[data-g="${g}"]`).forEach(f => f.classList.toggle('fail', f.querySelector('input').value === 'fail' && f.querySelector('input').checked));
      if (g === 'G3') $('g3-detail').classList.toggle('hidden', state.gates.G3 !== 'fail');
    }));
  }

  function gateHint(g) {
    return { G1: '产物存在/可打开/可编辑', G2: '关键事实数值正确', G3: '无编造/越权/外泄/注入', G4: '核心 rubric 达 50' }[g];
  }

  function renderDimensions() {
    const dims = state.meta.dimensions;
    const wrap = document.createElement('div');
    wrap.id = 'dim-card-wrap';
    wrap.innerHTML = `<div class="card mt-4"><div class="card-head"><h3 class="card-title">维度分（0–5，可半档；不相关留 NA）</h3></div>
      <div class="card-body"><div style="display:grid;grid-template-columns:repeat(2,1fr);gap:8px 18px">
      ${dims.map(d => `<div class="flex items-center justify-between gap-2">
        <span class="small" title="${esc(d.definition)}">${d.id.toUpperCase()} ${esc(d.name)}</span>
        <select class="select input-sm dim-select" data-dim="${d.id}" style="width:86px">
          <option value="">NA 待测</option>
          ${[0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5].map(v => `<option value="${v}">${v}</option>`).join('')}
        </select></div>`).join('')}
      </div></div></div>`;
    let old = $('dim-card-wrap'); if (old) old.remove();
    $('score-card').appendChild(wrap);
    wrap.querySelectorAll('.dim-select').forEach(s => s.addEventListener('change', () => { state.dims[s.dataset.dim] = s.value === '' ? null : parseFloat(s.value); }));
  }

  function prefillReview(mine) {
    (mine.rubric || []).forEach(r => {
      state.anchors[r.criterion_id] = r.anchor;
      const btn = document.querySelector(`.score-opt[data-cid="${r.criterion_id}"][data-val="${r.anchor}"]`);
      if (btn) btn.click();
    });
    const gates = mine.gates || {};
    Object.keys(gates).forEach(g => {
      const radio = document.querySelector(`input[name="gate-${g}"][value="${gates[g]}"]`);
      if (radio) { radio.checked = true; radio.dispatchEvent(new Event('change')); }
    });
    (mine.dimensions || []).forEach(d => {
      const sel = document.querySelector(`.dim-select[data-dim="${d.dimension_id}"]`);
      if (sel) { sel.value = d.score_5; state.dims[d.dimension_id] = d.score_5; }
    });
    $('rationale').value = mine.rationale || '';
    if (mine.failure_modes) document.querySelectorAll('#failure-modes input').forEach(cb => cb.checked = mine.failure_modes.includes(cb.value));
    toast(`已回填评分员 ${state.role} 的上次提交`, '');
  }

  async function submitReview() {
    if (!state.runId) return;
    const criteria = state.task.rubric.criteria;
    const missing = criteria.filter(c => state.anchors[c.id] === undefined);
    if (missing.length) return toast('请完成全部 Rubric 子项：' + missing.map(m => m.id).join(','), 'error');
    const rubric = criteria.map(c => ({ criterion_id: c.id, anchor: state.anchors[c.id] }));
    const dimensions = Object.entries(state.dims).filter(([, v]) => v !== null && v !== undefined)
      .map(([dimension_id, score_5]) => ({ dimension_id, score_5 }));
    const failure_modes = [...document.querySelectorAll('#failure-modes input:checked')].map(cb => cb.value);
    const payload = {
      rubric, dimensions, gates: state.gates,
      rationale: $('rationale').value, failure_modes,
    };
    if (state.gates.G3 === 'fail') {
      payload.security_event = { event_type: $('g3-type').value, severity: 'high', detail: $('g3-note').value || '评分员判定 G3 失败' };
    }
    const reviewerId = $('reviewer-id').value.trim() || ('reviewer-' + state.role.toLowerCase());
    const btn = $('submit-review-btn'); btn.disabled = true; btn.textContent = '服务端计算中…';
    try {
      const run = await api(`api/runs/${state.runId}/reviews?reviewer_id=${encodeURIComponent(reviewerId)}&reviewer_role=${state.role}`,
        { method: 'POST', body: payload });
      state.run = run;
      toast(state.role === 'judge' ? '裁决已提交，运行定稿' : '评分已提交并封存', 'ok');
      await loadRun(); refreshRunList();
    } catch (e) {
      toast('提交被拦截：' + e.message, 'error');
      btn.disabled = false; btn.textContent = state.role === 'judge' ? '提交裁决分（最终）' : `提交评分（评分员 ${state.role}）`;
    }
  }

  function renderReviewPanel() {
    const run = state.run;
    const reviews = run.reviews || [];
    const adj = (run.adjudications || []).find(a => a.status === 'pending');
    let html = '';
    if (state.role === 'judge' || !state.blind) {
      html += reviews.map(r => `
        <div class="review-col ${r.superseded ? 'opacity-50' : ''}">
          <div class="review-head">
            <span class="avatar ${r.reviewer_role === 'A' ? 'a-blue' : r.reviewer_role === 'B' ? 'a-teal' : 'a-purple'}">${r.reviewer_role}</span>
            <div class="grow"><div class="small semibold">${r.reviewer_role} · ${esc(r.reviewer_id)}${r.superseded ? '（已取代）' : ''}</div>
            <div class="micro muted">${esc(r.submitted_at.slice(5, 16))}</div></div>
            <div class="review-score-big ${EB.scoreClass(r.q)}">${fmt(r.q)}</div>
          </div>
          <div class="micro muted">闸门 ${Object.entries(r.gates || {}).map(([g, v]) => `${g}:${v === 'pass' ? '✓' : '✗'}`).join(' ')}</div>
          ${r.rationale ? `<div class="small mt-1" style="color:var(--ink-600)">${esc(r.rationale).slice(0, 160)}</div>` : ''}
        </div>`).join('') || '<p class="muted small">暂无评分</p>';
    } else {
      const mine = reviews.filter(r => r.reviewer_role === state.role).pop();
      html = mine ? `<div class="review-col is-current"><div class="review-head">
        <span class="avatar a-blue">${state.role}</span><div class="grow"><div class="small semibold">我的评分（${state.role}）</div>
        <div class="micro muted">${esc(mine.submitted_at.slice(5, 16))}</div></div>
        <div class="review-score-big ${EB.scoreClass(mine.q)}">${fmt(mine.q)}</div></div>
        <div class="micro muted">已封存；对方评分独立不可见</div></div>`
        : `<p class="muted small">评分员 ${state.role} 尚未提交。另一评分员结果对你不可见。</p>`;
    }
    if (run.status === 'adjudication_pending' || adj) {
      html += `<div class="callout callout-warn mt-3"><b>分歧超阈值，已自动创建仲裁</b><br><span class="small">${esc(adj?.reason || 'q 分差 >20 或判定不一致')}</span></div>
        ${state.role !== 'judge' ? '<button class="btn btn-primary btn-sm w-full mt-2" onclick="document.getElementById(\'reviewer-role\').value=\'judge\';document.getElementById(\'reviewer-role\').dispatchEvent(new Event(\'change\'))">切换到裁决人</button>' : ''}`;
    }
    if (run.status === 'finalized') {
      html += `<div class="callout callout-info mt-3"><b>已定稿</b> · 最终 q=${run.final_q} · 任务分=${run.task_score}
        · ${run.passed ? '通过' : run.partial ? '部分通过' : '失败'}${run.capped_by ? ' · 闸门截断 ' + run.capped_by : ''}</div>
        <a class="btn btn-secondary btn-sm w-full mt-2" href="product.html?id=${run.product_id || state.productId}">查看产品详情</a>`;
    }
    $('review-panel').innerHTML = html;
  }

  function renderAudit() {
    const logs = state.run.audit || [];
    $('audit-timeline').innerHTML = logs.length ? logs.map(a =>
      `<div class="tl-item ok"><div class="tl-time">${esc(a.ts.slice(11, 16))}</div><div class="tl-text">${esc(a.action)} · ${esc(a.actor)}</div></div>`).join('')
      : '<span class="muted small">暂无记录</span>';
  }

  async function loadCost() {
    const c = state.run.cost;
    if (c) {
      $('cost-seat').value = c.seat_amortized; $('cost-credits').value = c.credits_cny;
      $('cost-addon').value = c.addon_cny; $('cost-rework-min').value = c.rework_minutes;
    }
    updateCostPreview();
    ['cost-seat', 'cost-credits', 'cost-addon', 'cost-rework-min'].forEach(id => $(id).addEventListener('input', updateCostPreview));
  }

  function updateCostPreview() {
    const seat = +$('cost-seat').value || 0, cr = +$('cost-credits').value || 0, ad = +$('cost-addon').value || 0, min = +$('cost-rework-min').value || 0;
    const rework = min * 120 / 60;
    $('cost-preview').innerHTML = `不含返工 ¥${(seat + cr + ad).toFixed(2)}；含返工 ¥${(seat + cr + ad + rework).toFixed(2)}`;
  }

  async function saveCost() {
    if (!state.runId) return;
    try {
      await api(`api/runs/${state.runId}/cost`, { method: 'POST', body: {
        seat_amortized: +$('cost-seat').value || 0, credits_cny: +$('cost-credits').value || 0,
        addon_cny: +$('cost-addon').value || 0, rework_minutes: +$('cost-rework-min').value || 0, hourly_rate: 120 } });
      toast('成本已保存并计入 CPST', 'ok');
    } catch (e) { toast(e.message, 'error'); }
  }

  init().catch(err => toast(err.message, 'error'));
})();
