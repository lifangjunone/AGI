/* WorkBuddy credentials never enter localStorage or diagnostics. */
(function () {
  'use strict';
  const { api, esc, renderChrome } = EB;
  renderChrome('workbench');
  const $ = id => document.getElementById(id);
  const base = 'api/integrations/workbuddy';
  let connection = {}, submitting = false, refreshing = false, records = [];
  const active = ['queued', 'submitting', 'connecting', 'running', 'awaiting_permission', 'collecting'];
  const labels = { queued: '等待执行', submitting: '创建云端任务', connecting: '连接云端会话', running: '执行中', awaiting_permission: '等待你的审批', collecting: '取回产物', collected: '产物已采集 · 待评分', collection_pending: '产物待取回', recovered: '已恢复产物 · 执行过程待核实', interrupted: '执行中断 · 待核验', submission_unknown: '提交结果未知 · 请勿重发', blocked: '尚未执行', ended_incomplete: '本轮未完整结束' };
  function feedback(message, error = false) {
    $('feedback').textContent = message;
    $('feedback').style.color = error ? 'var(--danger-600,#b42318)' : 'var(--ink-700)';
  }
  function buttons() {
    const allowed = connection.connected && $('project').value && $('consent').checked && !submitting && !connection.busy;
    $('pilot').disabled = !allowed; $('single').disabled = !allowed;
    $('authorize').disabled = !connection.configured || connection.busy;
    $('disconnect').disabled = !connection.connected || connection.busy;
    $('save').disabled = connection.busy;
  }
  async function refresh() {
    if (refreshing) return;
    refreshing = true;
    try {
      connection = await api(base + '/status');
      $('callback').textContent = connection.redirect_uri;
      $('connection').textContent = connection.connected ? '已授权 · 可提交真实任务' : connection.configured ? '应用已配置 · 等待账户授权' : '尚未配置开发者应用';
      records = await api(base + '/jobs?project_id=' + encodeURIComponent($('project').value));
      renderJobs(); buttons();
    } catch (error) { feedback(error.message, true); }
    finally { refreshing = false; }
  }
  function renderJobs() {
    $('jobs').innerHTML = records.length ? records.map(j => {
      const permission = j.permission;
      const options = (permission?.params?.options || []).filter(o => ['allow_once', 'reject_once'].includes(o.kind));
      return `<article class="job"><h3>${esc(j.task_id)} · 第 ${j.run_index} 次 <span class="badge badge-neutral">${esc(labels[j.status] || j.status)}</span></h3>
      <p class="micro muted">${esc(j.created_at)} · 费用${j.cost_status === 'recorded' ? '已登记' : '待核实'}${j.stop_reason ? ' · 结束原因 ' + esc(j.stop_reason) : ''}</p>
      ${j.error ? `<p class="small">${esc(j.error)}</p>` : ''}
      ${permission ? `<div class="permission"><b>WorkBuddy 请求本次操作许可</b><pre>${esc(JSON.stringify(permission.params?.toolCall || permission.params, null, 2))}</pre><div class="connect-actions">${options.map(o => `<button class="btn btn-secondary btn-sm" data-job="${esc(j.id)}" data-option="${esc(o.optionId)}">${esc(o.name)}</button>`).join('')}</div>${options.length ? '' : '<p>此交互尚不支持，将保留日志并停止等待。</p>'}</div>` : ''}
      <div>${j.evidence.map(e => `<a class="small" href="${base}/evidence/${encodeURIComponent(e.id)}" download>${esc(e.filename)} · ${esc(e.level)}</a>`).join('')}</div>
      <div class="connect-actions"><a class="btn btn-ghost btn-sm" href="workbench.html?product=workbuddy&task=${encodeURIComponent(j.task_id)}&run=${encodeURIComponent(j.id)}&project=${encodeURIComponent($('project').value)}">打开评测与费用登记</a>${!active.includes(j.status) && j.remote_id ? `<button class="btn btn-secondary btn-sm" data-collect="${esc(j.id)}">重新取回结果（不重跑）</button>` : ''}</div></article>`;
    }).join('') : '<p class="muted mt-3">当前项目尚无真实运行。</p>';
  }
  async function submitTasks(pilot) {
    if (submitting) return;
    submitting = true; buttons();
    const project = $('project').value;
    const key = 'wb-pending-' + project + '-' + (pilot ? 'pilot' : $('task').value);
    // Persist only idempotency keys: a page refresh or lost HTTP response reuses the same requests.
    try {
      let requests = JSON.parse(localStorage.getItem(key) || 'null');
      if (!requests) {
        const tasks = pilot ? ['DOC-03', 'DOC-03', 'XLS-02', 'XLS-02', 'MTG-02', 'MTG-02'] : [$('task').value];
        requests = tasks.map(task_id => ({ project_id: project, task_id, request_key: crypto.randomUUID() }));
        localStorage.setItem(key, JSON.stringify(requests));
      }
      for (const body of requests) await api(base + '/jobs', { method: 'POST', body });
      localStorage.removeItem(key);
      feedback(`已提交 ${requests.length} 次独立运行，请在下方查看进度与审批。`);
    } catch (error) { feedback(error.message + '。提交标识已保留，再次点击会核对原提交。', true); }
    finally { submitting = false; await refresh(); buttons(); }
  }
  $('setup').addEventListener('submit', async event => {
    event.preventDefault(); $('save').disabled = true;
    const body = { client_id: $('client-id').value.trim(), client_secret: $('client-secret').value.trim() };
    $('client-secret').value = '';
    try { await api(base + '/configure', { method: 'POST', body }); feedback('应用凭据已保存，点击授权 WorkBuddy。'); await refresh(); }
    catch (error) { feedback(error.message, true); }
    finally { body.client_secret = ''; buttons(); }
  });
  $('authorize').onclick = async () => {
    try { const result = await api(base + '/authorize', { method: 'POST' }); window.location.assign(result.url); }
    catch (error) { feedback(error.message, true); }
  };
  $('disconnect').onclick = async () => {
    try { await api(base + '/disconnect', { method: 'POST' }); feedback('本地授权已断开。'); await refresh(); }
    catch (error) { feedback(error.message, true); }
  };
  $('project').onchange = refresh; $('consent').onchange = buttons;
  $('pilot').onclick = () => submitTasks(true); $('single').onclick = () => submitTasks(false);
  $('refresh').onclick = refresh;
  $('jobs').onclick = async event => {
    const button = event.target.closest('button'); if (!button) return;
    button.disabled = true;
    try {
      if (button.dataset.collect) await api(`${base}/jobs/${button.dataset.collect}/collect`, { method: 'POST' });
      if (button.dataset.option) {
        const job = records.find(j => j.id === button.dataset.job);
        await api(`${base}/jobs/${job.id}/permission`, { method: 'POST', body: { request_id: job.permission.id, option_id: button.dataset.option } });
      }
      await refresh();
    } catch (error) { feedback(error.message, true); button.disabled = false; }
  };
  async function init() {
    const projects = await api('api/projects');
    $('project').innerHTML = projects.length ? projects.map(p => `<option value="${esc(p.id)}">${esc(p.name)}</option>`).join('') : '<option value="">请先在工作台创建项目</option>';
    const selected = localStorage.getItem('eb_project');
    if (projects.some(p => p.id === selected)) $('project').value = selected;
    const oauth = new URLSearchParams(location.search).get('oauth');
    if (oauth) {
      feedback(oauth === 'connected' ? '授权已返回，正在核对权限。' : '授权未完成，请核验应用设置后重试。', oauth !== 'connected');
      history.replaceState(null, '', location.pathname);
    }
    await refresh();
    setInterval(() => { if (!document.hidden) refresh(); }, 5000);
  }
  init().catch(e => feedback(e.message, true));
})();
