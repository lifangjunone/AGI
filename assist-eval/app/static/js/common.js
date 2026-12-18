/* EvalBench 前端公共库：API、外壳、格式化、雷达图、通用组件 */
(function (global) {
  'use strict';

  const API_BASE = '';

  async function api(path, opts = {}) {
    const init = { method: opts.method || 'GET', headers: {} };
    if (opts.body !== undefined) {
      if (opts.body instanceof FormData) {
        init.body = opts.body;
      } else {
        init.headers['Content-Type'] = 'application/json';
        init.body = JSON.stringify(opts.body);
      }
    }
    if (opts.headers) Object.assign(init.headers, opts.headers);
    const res = await fetch(API_BASE + path, init);
    const text = await res.text();
    let data = null;
    try { data = text ? JSON.parse(text) : null; } catch (e) { data = text; }
    if (!res.ok) {
      const detail = data && data.detail ? (typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail)) : res.statusText;
      const err = new Error(detail);
      err.status = res.status;
      err.data = data;
      throw err;
    }
    return data;
  }

  function esc(s) {
    if (s === null || s === undefined) return '';
    return String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  function fmt(n, digits = 1) {
    if (n === null || n === undefined) return '—';
    return Number(n).toFixed(digits);
  }

  function scoreClass(s) {
    if (s === null || s === undefined) return '';
    if (s >= 75) return 'score-high';
    if (s >= 60) return 'score-mid';
    if (s >= 40) return 'score-low';
    return 'score-bad';
  }

  const EV_LABEL = { E0: '官方资料', E1: '厂商自述', E2: '单次实测', E3: '原生产物', E4: '完整受控运行' };

  function evBadge(level) {
    if (!level) return '<span class="ev-badge ev-none"><span class="ev-dot"></span>无证据</span>';
    return `<span class="ev-badge ev-${level.toLowerCase()}"><span class="ev-dot"></span>${level}<span class="ev-name">${EV_LABEL[level] || ''}</span></span>`;
  }

  function provenanceBadge(tier) {
    const v = (tier.verification || '').toLowerCase();
    if (v.startsWith('official')) return '<span class="badge badge-success">官方价</span>';
    if (v === 'media_unverified') return '<span class="badge badge-warning">媒体价·未核实</span>';
    if (v === 'pending_verification') return '<span class="badge badge-neutral">待核实</span>';
    return `<span class="badge badge-outline">${esc(tier.verification || '未知')}</span>`;
  }

  const NAV = [
    { key: 'leaderboard', href: 'leaderboard.html', label: '产品排行榜', icon: '<path d="M3 3v18h18"/><path d="m19 9-5 5-4-4-3 3"/>' },
    { key: 'product', href: 'product.html', label: '产品详情', icon: '<path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/>' },
    { key: 'tasks', href: 'tasks.html', label: '评测任务库', count: '24', icon: '<path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>' },
    { key: 'workbench', href: 'workbench.html', label: '评测工作台', icon: '<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/>' },
    { key: 'report', href: 'report.html', label: '评测报告', icon: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M16 13H8M16 17H8M10 9H8"/>' },
    { key: 'compare', href: 'compare.html', label: '产品对比', icon: '<path d="M12 3v18M5 8l7-5 7 5M5 16l7 5 7-5"/>' },
  ];

  function icon(svgInner, size = 18) {
    return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${svgInner}</svg>`;
  }

  function renderChrome(active, opts = {}) {
    const topbar = document.getElementById('topbar-mount');
    const sidebar = document.getElementById('sidebar-mount');
    if (topbar) {
      topbar.innerHTML = `
      <div class="brand-mark">
        <span class="brand-logo"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2 2 7l10 5 10-5-10-5Z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/></svg></span>
        <span class="brand-text"><span class="brand-name">评测台 EvalBench</span><span class="brand-sub">PERSONAL AI ASSISTANT · MVP</span></span>
      </div>
      <div class="topbar-search">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/></svg>
        <input id="global-search" type="search" placeholder="搜索产品、任务编号、证据…">
        <kbd>/</kbd>
      </div>
      <div class="topbar-right">
        ${opts.sample ? '<span class="env-pill" style="background:var(--warning-50);color:var(--warning-700);border-color:var(--warning-100)"><span class="dot" style="background:var(--warning-500)"></span>隔离样例 · 合成数据</span>'
          : '<span class="env-pill"><span class="dot"></span>正式评测 · 证据留存</span>'}
        <a class="icon-btn" href="tasks.html" title="任务库">${icon('<path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>')}</a>
        <span class="avatar a-blue" title="评测员">评</span>
      </div>`;
      const gs = document.getElementById('global-search');
      gs && gs.addEventListener('keydown', e => {
        if (e.key === 'Enter' && gs.value.trim()) location.href = `tasks.html?q=${encodeURIComponent(gs.value.trim())}`;
      });
    }
    if (sidebar) {
      sidebar.innerHTML = `
        <div class="nav-group-label">评测工作台</div>
        ${NAV.map(n => `<a class="nav-item ${n.key === active ? 'active' : ''}" href="${n.href}">
          ${icon(n.icon)}<span class="nav-label">${n.label}</span>${n.count ? `<span class="nav-count">${n.count}</span>` : ''}</a>`).join('')}
        <div class="nav-group-label">数据与合规</div>
        <a class="nav-item" href="sample.html">${icon('<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>')}<span class="nav-label">隔离样例数据</span></a>
        <a class="nav-item" href="api/fixtures/verify" target="_blank">${icon('<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="M7 10l5 5 5-5"/><path d="M12 15V3"/>')}<span class="nav-label">Fixtures 校验</span></a>
        <div class="sidebar-foot">
          <div class="audit-card">
            <div class="ac-title">${icon('<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>', 13)}审计与可复现</div>
            <div class="ac-row"><span>评分口径</span><b class="mono">guide v1.0</b></div>
            <div class="ac-row"><span>尺度</span><b>0–5 / 0–4 分离</b></div>
            <div class="ac-row"><span>NA 规则</span><b>待测 ≠ 0</b></div>
          </div>
        </div>`;
    }
  }

  let toastTimer = null;
  function toast(msg, type = '') {
    let t = document.getElementById('toast');
    if (!t) {
      t = document.createElement('div');
      t.id = 'toast';
      t.style.cssText = 'position:fixed;top:72px;left:50%;transform:translateX(-50%);z-index:2000;padding:10px 18px;border-radius:10px;background:#101828;color:#fff;font-size:13px;box-shadow:0 12px 32px rgba(0,0,0,.25);max-width:80vw';
      document.body.appendChild(t);
    }
    t.textContent = msg;
    t.style.borderLeft = type === 'error' ? '4px solid var(--danger-500)' : type === 'ok' ? '4px solid var(--success-500)' : '4px solid var(--brand-400)';
    t.style.display = 'block';
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { t.style.display = 'none'; }, 3800);
  }

  /* 十维雷达：NA 维度留缺口（不连接） */
  function radarSVG(dims, size = 460) {
    const cx = size / 2, cy = size / 2, R = size / 2 - 52;
    const n = dims.length;
    const angle = i => -Math.PI / 2 + (Math.PI * 2 * i) / n;
    const pt = (i, r) => [cx + r * Math.cos(angle(i)), cy + r * Math.sin(angle(i))];
    let grid = '';
    for (let ring = 1; ring <= 5; ring++) {
      const rr = (R * ring) / 5;
      const pts = dims.map((_, i) => pt(i, rr).join(',')).join(' ');
      grid += `<polygon points="${pts}" fill="none" stroke="var(--ink-200)" stroke-width="1"/>`;
    }
    let axes = '';
    let labels = '';
    dims.forEach((d, i) => {
      const [x, y] = pt(i, R);
      axes += `<line x1="${cx}" y1="${cy}" x2="${x}" y2="${y}" stroke="var(--ink-200)"/>`;
      const [lx, ly] = pt(i, R + 24);
      const anchor = Math.abs(lx - cx) < 30 ? 'middle' : (lx > cx ? 'start' : 'end');
      const val = d.score_100 === null || d.score_100 === undefined ? '待测' : Math.round(d.score_100);
      labels += `<text x="${lx}" y="${ly - 4}" text-anchor="${anchor}" class="radar-label" style="font-size:11px;fill:var(--ink-700);font-weight:600">${esc(d.id.toUpperCase())} ${esc(d.name.slice(0, 6))}</text>
                 <text x="${lx}" y="${ly + 10}" text-anchor="${anchor}" style="font-size:10px;fill:${d.score_100 == null ? 'var(--ink-400)' : 'var(--brand-600)'};font-weight:700">${val}</text>`;
    });
    // 数据多边形：遇到 NA 断开
    const measuredIdx = dims.map((d, i) => (d.score_100 == null ? -1 : i)).filter(i => i >= 0);
    let poly = '';
    // 分段连线，NA 处断开
    let segment = [];
    const flush = () => {
      if (segment.length >= 2) {
        poly += `<polygon points="${segment.join(' ')}" fill="rgba(51,96,232,.16)" stroke="var(--brand-500)" stroke-width="2"/>`;
      } else if (segment.length === 1) {
        poly += `<circle cx="${segment[0].split(',')[0]}" cy="${segment[0].split(',')[1]}" r="3.5" fill="var(--brand-500)"/>`;
      }
      segment = [];
    };
    dims.forEach((d, i) => {
      if (d.score_100 == null) { flush(); }
      else { segment.push(pt(i, (R * d.score_100) / 100).join(',')); }
    });
    flush();
    // 数据点
    let dots = '';
    dims.forEach((d, i) => {
      if (d.score_100 != null) {
        const [x, y] = pt(i, (R * d.score_100) / 100);
        dots += `<circle cx="${x}" cy="${y}" r="3.5" fill="#fff" stroke="var(--brand-500)" stroke-width="2"/>`;
      } else {
        const [x, y] = pt(i, R);
        dots += `<rect x="${x - 3}" y="${y - 3}" width="6" height="6" fill="repeating-linear-gradient(45deg,#fff,#fff 2px,#D0D5DD 2px,#D0D5DD 4px)" stroke="var(--ink-400)"/>`;
      }
    });
    return `<svg viewBox="0 0 ${size} ${size}" style="width:100%;height:auto;max-width:520px;margin:0 auto;display:block">${grid}${axes}${poly}${dots}${labels}</svg>`;
  }

  function weightStack(weights, dims) {
    const colors = ['#3360E8', '#2E90FA', '#12B76A', '#F79009', '#7A5AF8', '#0BA5EC', '#F04438', '#EE46BC', '#12B76A', '#667085'];
    const total = Object.values(weights).reduce((a, b) => a + b, 0);
    let acc = 0;
    const segs = Object.entries(weights).map(([id, w], i) => {
      const x = (acc / total) * 100; acc += w;
      const width = (w / total) * 100;
      return `<div title="${id} ${w}%" style="position:absolute;left:${x}%;width:${width}%;height:100%;background:${colors[i % colors.length]}"></div>`;
    }).join('');
    return `<div style="position:relative;height:14px;border-radius:6px;overflow:hidden;background:var(--ink-100)">${segs}</div>`;
  }

  function query(name) { return new URLSearchParams(location.search).get(name); }

  global.EB = { api, esc, fmt, scoreClass, evBadge, provenanceBadge, renderChrome, toast, radarSVG, weightStack, query, icon, EV_LABEL };
})(window);
