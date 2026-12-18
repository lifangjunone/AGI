"""Read-only findings dashboard served from the SQLite scan history."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse

from . import __version__
from .db import HistoryStore

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MCP Sentinel — findings dashboard</title>
<style>
  :root {
    --bg: #0b0e14;
    --panel: #11161f;
    --panel-2: #151c27;
    --line: #222c3a;
    --text: #d7dee9;
    --muted: #8592a6;
    --accent: #4fd1c5;
    --critical: #ff5d73;
    --high: #ff9f5a;
    --medium: #f5d76e;
    --low: #63b3ed;
    --info: #8f9bb3;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; background: radial-gradient(1200px 500px at 15% -10%, #172333 0%, var(--bg) 55%);
    color: var(--text); font: 14px/1.5 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    min-height: 100vh;
  }
  header { padding: 28px 32px 18px; border-bottom: 1px solid var(--line); display: flex; flex-wrap: wrap; gap: 16px; align-items: center; justify-content: space-between; }
  .brand { display: flex; align-items: baseline; gap: 12px; }
  .brand h1 { margin: 0; font-size: 22px; letter-spacing: 3px; font-weight: 700; }
  .brand h1 span { color: var(--accent); }
  .brand .sub { color: var(--muted); font-size: 12px; letter-spacing: .4px; }
  .pills { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
  .pill { border: 1px solid var(--line); background: var(--panel); color: var(--muted); padding: 4px 10px; border-radius: 999px; font-size: 12px; }
  .pill.ok { color: var(--accent); border-color: #1f4b47; }
  main { padding: 24px 32px 48px; max-width: 1500px; margin: 0 auto; }
  .cards { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 12px; margin-bottom: 18px; }
  .card { background: linear-gradient(180deg, var(--panel-2), var(--panel)); border: 1px solid var(--line); border-radius: 10px; padding: 14px 16px; }
  .card .label { color: var(--muted); font-size: 11px; letter-spacing: 1.2px; text-transform: uppercase; }
  .card .value { font-size: 28px; font-weight: 700; margin-top: 4px; }
  .card.critical .value { color: var(--critical); }
  .card.high .value { color: var(--high); }
  .card.medium .value { color: var(--medium); }
  .card.low .value { color: var(--low); }
  .meta { display: flex; flex-wrap: wrap; gap: 18px; color: var(--muted); font-size: 12px; border: 1px solid var(--line); background: var(--panel); border-radius: 10px; padding: 12px 16px; margin-bottom: 18px; }
  .meta b { color: var(--text); font-weight: 600; }
  .toolbar { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-bottom: 14px; }
  select, input[type=search] { background: var(--panel); color: var(--text); border: 1px solid var(--line); border-radius: 8px; padding: 8px 10px; font: inherit; font-size: 12px; }
  input[type=search] { min-width: 240px; }
  .chip { border: 1px solid var(--line); background: var(--panel); color: var(--muted); padding: 6px 12px; border-radius: 999px; cursor: pointer; font-size: 12px; }
  .chip.active { color: var(--bg); background: var(--accent); border-color: var(--accent); font-weight: 700; }
  .chip .n { opacity: .7; margin-left: 6px; }
  .spacer { flex: 1; }
  .btn { color: var(--accent); text-decoration: none; border: 1px solid #1f4b47; padding: 7px 12px; border-radius: 8px; font-size: 12px; background: #0e1b1c; }
  table { width: 100%; border-collapse: collapse; background: var(--panel); border: 1px solid var(--line); border-radius: 10px; overflow: hidden; }
  th { text-align: left; font-size: 11px; color: var(--muted); letter-spacing: 1px; text-transform: uppercase; padding: 10px 12px; background: #0e131b; border-bottom: 1px solid var(--line); }
  td { padding: 12px; border-bottom: 1px solid #1a2330; vertical-align: top; }
  tr:last-child td { border-bottom: none; }
  tr:hover td { background: #131b26; }
  .sev { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 10px; font-weight: 700; letter-spacing: .8px; border: 1px solid currentColor; }
  .sev-critical { color: var(--critical); background: #2a1119; }
  .sev-high { color: var(--high); background: #2a1c11; }
  .sev-medium { color: var(--medium); background: #2a2711; }
  .sev-low { color: var(--low); background: #101f2c; }
  .sev-info { color: var(--info); background: #171e29; }
  code, .mono { font-family: inherit; }
  .rule { color: var(--accent); font-weight: 700; }
  .server { font-weight: 600; }
  .tool { color: var(--muted); font-size: 12px; }
  .loc { color: var(--muted); font-size: 12px; word-break: break-all; }
  .msg { max-width: 780px; }
  details { margin-top: 8px; }
  summary { cursor: pointer; color: var(--muted); font-size: 12px; }
  summary:hover { color: var(--accent); }
  .evidence { margin: 8px 0 0; padding: 10px; background: #0a0f16; border: 1px solid var(--line); border-left: 2px solid var(--critical); border-radius: 6px; white-space: pre-wrap; word-break: break-word; color: #b9c4d4; font-size: 12px; }
  .remediation { margin: 8px 0 0; color: var(--muted); font-size: 12px; }
  .empty { border: 1px dashed var(--line); border-radius: 12px; padding: 48px 24px; text-align: center; color: var(--muted); background: var(--panel); }
  .empty h2 { color: var(--text); margin: 0 0 8px; font-size: 17px; }
  .empty code { color: var(--accent); background: #0a0f16; padding: 2px 6px; border-radius: 4px; }
  .banner { display: none; margin-bottom: 14px; padding: 10px 14px; border-radius: 8px; border: 1px solid #5a2a33; background: #241016; color: #ffb3c0; font-size: 12px; }
  footer { color: var(--muted); font-size: 11px; padding: 18px 32px 28px; text-align: center; }
  .hidden { display: none !important; }
  @media (max-width: 1100px) { .cards { grid-template-columns: repeat(3, 1fr); } }
  @media (max-width: 700px) { main, header { padding-left: 16px; padding-right: 16px; } .cards { grid-template-columns: repeat(2, 1fr); } th:nth-child(3), td:nth-child(3) { display: none; } }
</style>
</head>
<body>
<header>
  <div class="brand">
    <h1>MCP <span>SENTINEL</span></h1>
    <div class="sub">MCP server audit · lockfile · CI gate</div>
  </div>
  <div class="pills">
    <span class="pill ok" id="health">● online</span>
    <span class="pill">v__VERSION__</span>
    <a class="btn hidden" id="sarif-link" href="#">Download SARIF</a>
  </div>
</header>
<main>
  <div class="banner" id="banner"></div>
  <section class="cards">
    <div class="card"><div class="label">Findings</div><div class="value" id="count-total">0</div></div>
    <div class="card critical"><div class="label">Critical</div><div class="value" id="count-critical">0</div></div>
    <div class="card high"><div class="label">High</div><div class="value" id="count-high">0</div></div>
    <div class="card medium"><div class="label">Medium</div><div class="value" id="count-medium">0</div></div>
    <div class="card low"><div class="label">Low</div><div class="value" id="count-low">0</div></div>
    <div class="card"><div class="label">Info</div><div class="value" id="count-info">0</div></div>
  </section>
  <section class="meta" id="meta">
    <span>No scan loaded</span>
  </section>
  <div class="toolbar" id="toolbar">
    <select id="scan-select" aria-label="Scan history"></select>
    <span class="spacer"></span>
    <button class="chip active" data-severity="all">ALL <span class="n" id="chip-all">0</span></button>
    <button class="chip" data-severity="critical">CRIT <span class="n" id="chip-critical">0</span></button>
    <button class="chip" data-severity="high">HIGH <span class="n" id="chip-high">0</span></button>
    <button class="chip" data-severity="medium">MED <span class="n" id="chip-medium">0</span></button>
    <button class="chip" data-severity="low">LOW <span class="n" id="chip-low">0</span></button>
    <button class="chip" data-severity="info">INFO <span class="n" id="chip-info">0</span></button>
    <select id="server-select" aria-label="Server filter"><option value="all">All servers</option></select>
    <input id="search" type="search" placeholder="Search rule, tool, message…" aria-label="Search findings">
  </div>
  <div id="content"></div>
  <div class="empty" id="empty" style="display:none">
    <h2>No scans recorded yet</h2>
    <p>Run <code>mcp-sentinel scan fixtures/risky fixtures/poisoned</code> and refresh this page.</p>
  </div>
</main>
<footer>Static analysis only. Findings are graded heuristics — verify before acting. Data never leaves this database.</footer>
<script>
const state = { scans: [], scan: null, severity: 'all', server: 'all', query: '' };
const $ = (id) => document.getElementById(id);

function esc(value) { return value === null || value === undefined ? '' : String(value); }

function setBanner(text) {
  const banner = $('banner');
  if (!text) { banner.style.display = 'none'; return; }
  banner.textContent = text; banner.style.display = 'block';
}

async function getJSON(url) {
  const response = await fetch(url, { cache: 'no-store' });
  if (!response.ok) throw new Error(url + ' -> HTTP ' + response.status);
  return response.json();
}

function renderScanOptions() {
  const select = $('scan-select');
  select.innerHTML = '';
  for (const scan of state.scans) {
    const option = document.createElement('option');
    option.value = scan.id;
    option.textContent = '#' + scan.id + ' · ' + scan.created_at.replace('T', ' ').replace('+00:00', 'Z') + ' · ' + scan.total + ' findings';
    select.appendChild(option);
  }
  select.onchange = () => selectScan(Number(select.value));
}

function renderMeta(scan) {
  const result = scan.result || {};
  const exitLabel = scan.exit_code === 0 ? 'PASS' : (scan.exit_code === 2 ? 'GATE FAILED' : 'ERROR');
  $('meta').innerHTML = '';
  const items = [
    ['Scan', '#' + scan.id],
    ['Time', scan.created_at],
    ['Targets', (scan.targets || []).join(', ') || '.'],
    ['Servers', (result.servers || []).length],
    ['Tools', (result.servers || []).reduce((sum, item) => sum + (item.tool_count || 0), 0)],
    ['Duration', (scan.duration_ms || 0) + ' ms'],
    ['Gate', exitLabel + ' (exit ' + scan.exit_code + ')'],
  ];
  for (const [label, value] of items) {
    const span = document.createElement('span');
    const b = document.createElement('b');
    b.textContent = label + ': ';
    span.appendChild(b);
    span.appendChild(document.createTextNode(esc(value)));
    $('meta').appendChild(span);
  }
}

function setCounts(scan) {
  const counts = scan.counts || {};
  $('count-total').textContent = counts.total || 0;
  for (const severity of ['critical', 'high', 'medium', 'low', 'info']) {
    $('count-' + severity).textContent = counts[severity] || 0;
    $('chip-' + severity).textContent = counts[severity] || 0;
  }
  $('chip-all').textContent = counts.total || 0;
}

function populateServers(findings) {
  const select = $('server-select');
  const current = select.value || 'all';
  select.innerHTML = '<option value="all">All servers</option>';
  const names = [...new Set(findings.map((item) => item.server).filter(Boolean))].sort();
  for (const name of names) {
    const option = document.createElement('option');
    option.value = name; option.textContent = name;
    select.appendChild(option);
  }
  select.value = names.includes(current) ? current : 'all';
  state.server = select.value;
}

function matches(finding) {
  if (state.severity !== 'all' && finding.severity !== state.severity) return false;
  if (state.server !== 'all' && finding.server !== state.server) return false;
  if (state.query) {
    const haystack = [finding.rule_id, finding.server, finding.tool, finding.message, finding.evidence].join(' ').toLowerCase();
    if (!haystack.includes(state.query)) return false;
  }
  return true;
}

function renderFindings() {
  const content = $('content');
  const findings = (state.scan && state.scan.result && state.scan.result.findings) || [];
  const visible = findings.filter(matches);
  content.innerHTML = '';
  $('empty').style.display = 'none';
  if (!findings.length) {
    $('empty').style.display = 'block';
    return;
  }
  const table = document.createElement('table');
  const head = document.createElement('thead');
  head.innerHTML = '<tr><th>Severity</th><th>Rule</th><th>Server / Tool</th><th>Location</th><th>Finding</th></tr>';
  table.appendChild(head);
  const body = document.createElement('tbody');
  for (const finding of visible) {
    const row = document.createElement('tr');

    const severityCell = document.createElement('td');
    const badge = document.createElement('span');
    badge.className = 'sev sev-' + finding.severity;
    badge.textContent = finding.severity.toUpperCase();
    severityCell.appendChild(badge);
    row.appendChild(severityCell);

    const ruleCell = document.createElement('td');
    const rule = document.createElement('code');
    rule.className = 'rule'; rule.textContent = finding.rule_id;
    ruleCell.appendChild(rule);
    row.appendChild(ruleCell);

    const serverCell = document.createElement('td');
    const server = document.createElement('div');
    server.className = 'server'; server.textContent = finding.server || '—';
    serverCell.appendChild(server);
    if (finding.tool) {
      const tool = document.createElement('div');
      tool.className = 'tool'; tool.textContent = finding.tool;
      serverCell.appendChild(tool);
    }
    row.appendChild(serverCell);

    const locCell = document.createElement('td');
    locCell.className = 'loc';
    locCell.textContent = finding.file ? finding.file + (finding.line ? ':' + finding.line : '') : '—';
    row.appendChild(locCell);

    const messageCell = document.createElement('td');
    const message = document.createElement('div');
    message.className = 'msg'; message.textContent = finding.message;
    messageCell.appendChild(message);
    if (finding.evidence || finding.remediation) {
      const details = document.createElement('details');
      const summary = document.createElement('summary');
      summary.textContent = 'Evidence & remediation';
      details.appendChild(summary);
      if (finding.evidence) {
        const evidence = document.createElement('pre');
        evidence.className = 'evidence'; evidence.textContent = finding.evidence;
        details.appendChild(evidence);
      }
      if (finding.remediation) {
        const remediation = document.createElement('p');
        remediation.className = 'remediation'; remediation.textContent = 'Fix: ' + finding.remediation;
        details.appendChild(remediation);
      }
      messageCell.appendChild(details);
    }
    row.appendChild(messageCell);
    body.appendChild(row);
  }
  table.appendChild(body);
  if (!visible.length) {
    const empty = document.createElement('div');
    empty.className = 'empty';
    empty.textContent = 'No findings match the current filters.';
    content.appendChild(empty);
    return;
  }
  content.appendChild(table);
}

function renderAll() {
  if (!state.scan) return;
  setCounts(state.scan);
  renderMeta(state.scan);
  populateServers((state.scan.result && state.scan.result.findings) || []);
  renderFindings();
  const link = $('sarif-link');
  link.href = 'api/sarif/' + state.scan.id;
  link.classList.remove('hidden');
}

async function selectScan(id) {
  try {
    setBanner('');
    state.scan = await getJSON('api/scans/' + id);
    $('scan-select').value = String(id);
    state.severity = 'all'; state.server = 'all'; state.query = '';
    $('search').value = ''; $('server-select').value = 'all';
    document.querySelectorAll('.chip').forEach((chip) => chip.classList.toggle('active', chip.dataset.severity === 'all'));
    renderAll();
  } catch (error) {
    setBanner('Could not load scan: ' + error.message);
  }
}

async function boot() {
  try {
    const health = await getJSON('healthz');
    $('health').textContent = '● ' + health.status;
  } catch (_) { $('health').textContent = '● offline'; }
  try {
    state.scans = await getJSON('api/scans');
    renderScanOptions();
    if (!state.scans.length) {
      $('empty').style.display = 'block';
      $('toolbar').classList.add('hidden');
      return;
    }
    await selectScan(state.scans[0].id);
  } catch (error) {
    setBanner('Could not load scan history: ' + error.message);
  }
}

document.querySelectorAll('.chip').forEach((chip) => {
  chip.addEventListener('click', () => {
    state.severity = chip.dataset.severity;
    document.querySelectorAll('.chip').forEach((item) => item.classList.toggle('active', item === chip));
    renderFindings();
  });
});
$('server-select').addEventListener('change', (event) => { state.server = event.target.value; renderFindings(); });
$('search').addEventListener('input', (event) => { state.query = event.target.value.toLowerCase(); renderFindings(); });
boot();
</script>
</body>
</html>
"""


class DashboardHandler(BaseHTTPRequestHandler):
    server_version = f"MCP-Sentinel/{__version__}"
    store: HistoryStore

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - stdlib signature
        return

    def _send(self, status: int, content: bytes, content_type: str, extra: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src 'self' data:; connect-src 'self'",
        )
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(content)

    def _json(self, payload: Any, status: int = 200) -> None:
        self._send(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self) -> None:  # noqa: N802 - stdlib signature
        path = urlparse(self.path).path
        if path == "/":
            html = PAGE.replace("__VERSION__", __version__).encode("utf-8")
            self._send(200, html, "text/html; charset=utf-8")
            return
        if path == "/healthz":
            self._json({"status": "ok", "version": __version__})
            return
        if path == "/api/scans":
            self._json(self.store.list_scans(limit=50))
            return
        if path == "/api/latest":
            latest = self.store.latest()
            if latest is None:
                self._json({"scan": None})
            else:
                self._json(latest)
            return
        if path.startswith("/api/scans/"):
            try:
                scan_id = int(path.rsplit("/", 1)[-1])
            except ValueError:
                self._json({"error": "invalid scan id"}, 400)
                return
            scan = self.store.get_scan(scan_id)
            if scan is None:
                self._json({"error": "scan not found"}, 404)
                return
            self._json(scan)
            return
        if path.startswith("/api/sarif/"):
            try:
                scan_id = int(path.rsplit("/", 1)[-1])
            except ValueError:
                self._json({"error": "invalid scan id"}, 400)
                return
            scan = self.store.get_scan(scan_id)
            if scan is None:
                self._json({"error": "scan not found"}, 404)
                return
            payload = json.dumps(scan["sarif"], indent=2, ensure_ascii=False).encode("utf-8")
            self._send(
                200,
                payload,
                "application/sarif+json; charset=utf-8",
                {"Content-Disposition": f'attachment; filename="mcp-sentinel-scan-{scan_id}.sarif"'},
            )
            return
        if path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        self._json({"error": "not found"}, 404)


class SentinelHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def make_server(store: HistoryStore, host: str = "0.0.0.0", port: int = 8765) -> ThreadingHTTPServer:
    handler = type("BoundDashboardHandler", (DashboardHandler,), {"store": store})
    httpd = SentinelHTTPServer((host, port), handler)
    return httpd


def serve(store: HistoryStore, host: str = "0.0.0.0", port: int = 8765) -> tuple[ThreadingHTTPServer, str]:
    httpd = make_server(store, host, port)
    actual_port = httpd.server_address[1]
    display_host = "localhost" if host in {"0.0.0.0", "127.0.0.1", "::"} else host
    return httpd, f"http://{display_host}:{actual_port}"
