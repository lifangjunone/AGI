(() => {
const KEY = "playlearn-progress-v1";
const $ = s => document.querySelector(s), app = $("#app");
let C = window.PLAY_CATALOG, P = JSON.parse(localStorage.getItem(KEY) || "{}");
const save = () => localStorage.setItem(KEY, JSON.stringify(P));
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const h = (html) => { app.innerHTML = html; window.scrollTo(0, 0); };
function stars() { const n = Object.values(P).reduce((s, v) => s + (v.stars || 0), 0); $("#score").textContent = `⭐ ${n} / ${C.levels.length * 3}`; }

function home() {
  stars();
  h(`<h1>你是总指挥 agent</h1><p class="muted">5 个关卡，亲手体验 AI 和 agent 背后的门道：上下文、工具、拆解、任务说明、验证。</p>
  <div class="grid">${C.levels.map((L, i) => { const p = P[L.id];
    return `<div class="card level" data-i="${i}"><div><b>${L.order}. ${esc(L.title)}</b><div class="muted">${esc(L.subtitle || "")}</div></div>
    <span class="badge ${p ? "done" : ""}">${p ? "⭐".repeat(p.stars) : "未开始"}</span></div>`; }).join("")}</div>
  <p><button id="reset">重置进度</button></p>`);
  app.querySelectorAll(".level").forEach(e => e.onclick = () => play(+e.dataset.i));
  $("#reset").onclick = () => { if (confirm("清空本浏览器的进度？")) { P = {}; save(); home(); } };
}

function play(i) {
  const L = C.levels[i]; let r = 0, good = 0;
  const intro = () => h(`<p class="muted">第 ${L.order} 关</p><h1>${esc(L.title)}</h1><p class="concept">${esc(L.concept)}</p>
    <button class="primary" id="go">开始</button>`);
  intro(); $("#go").onclick = next;
  function next() { if (r >= L.rounds.length) return finish(); const R = L.rounds[r++];
    ({ slots, choice, order, judge })[L.type](R, ok => { if (ok) good++; }); }
  function head(t) { return `<p class="muted">${esc(L.title)} · 第 ${r}/${L.rounds.length} 回合</p><h2>${t}</h2>`; }
  function nextBtn(fb, ok) { app.insertAdjacentHTML("beforeend", `<div class="fb ${ok ? "ok" : "bad"}">${fb}</div><p><button class="primary" id="nx">${r >= L.rounds.length ? "看结果" : "下一回合"}</button></p>`); $("#nx").onclick = next; }

  function slots(R, done) {
    const sel = new Set();
    const draw = () => { const used = R.cards.filter(c => sel.has(c.id)).reduce((s, c) => s + c.cost, 0);
      h(head(esc(R.task)) + `<p class="muted">把资料放进上下文窗口（容量 ${R.capacity}）。</p>
      <div class="meter ${used > R.capacity ? "over" : ""}"><i style="width:${Math.min(100, used / R.capacity * 100)}%"></i></div><p>${used} / ${R.capacity}</p>
      <div class="grid">${R.cards.map(c => `<button data-id="${c.id}" class="${sel.has(c.id) ? "sel" : ""}">${esc(c.text)} <span class="badge">占 ${c.cost}</span></button>`).join("")}</div>
      <p><button class="primary" id="sub" ${used > R.capacity || !sel.size ? "disabled" : ""}>交给 AI 回答</button></p>`);
      app.querySelectorAll("[data-id]").forEach(b => b.onclick = () => { const id = b.dataset.id; sel.has(id) ? sel.delete(id) : sel.add(id); draw(); });
      $("#sub").onclick = () => { const ok = R.cards.filter(c => c.need).every(c => sel.has(c.id));
        app.querySelectorAll("[data-id]").forEach(b => { const c = R.cards.find(x => x.id === b.dataset.id); b.disabled = true; if (c.need) b.classList.add("ok"); });
        $("#sub").remove(); done(ok); nextBtn((ok ? "✅ " + R.win : "❌ " + R.lose), ok); }; };
    draw();
  }
  function choice(R, done) {
    h(head(esc(R.prompt)) + `<div class="grid">${R.options.map((o, k) => `<button data-k="${k}">${esc(o.text)}</button>`).join("")}</div>`);
    app.querySelectorAll("[data-k]").forEach(b => b.onclick = () => { const o = R.options[+b.dataset.k];
      app.querySelectorAll("[data-k]").forEach(x => { x.disabled = true; if (R.options[+x.dataset.k].best) x.classList.add("ok"); });
      if (!o.best) b.classList.add("bad"); done(o.best);
      const best = R.options.find(x => x.best);
      nextBtn((o.best ? "✅ " : "❌ ") + esc(o.result) + (o.best ? "" : `<br><br>更好的做法：${esc(best.text)} → ${esc(best.result)}`), o.best); });
  }
  function order(R, done) {
    const waves = Array.from({ length: R.maxWaves }, () => []); let pick = null;
    const placed = id => waves.some(w => w.includes(id));
    const draw = () => { h(head("目标：" + esc(R.goal)) + `<p class="muted">先点一个任务，再点它要放进的执行轮次。同一轮里的任务并行执行。最少可以 ${R.best} 轮完成。</p>
      <div class="row">${R.tasks.filter(t => !placed(t.id)).map(t => `<button class="chip ${pick === t.id ? "sel" : ""}" data-t="${t.id}">${esc(t.text)}</button>`).join("") || '<span class="muted">全部排好了</span>'}</div>
      ${waves.map((w, k) => `<div class="wave" data-w="${k}"><span class="muted">第${k + 1}轮</span>${w.map(id => `<button class="chip" data-rm="${id}">${esc(R.tasks.find(t => t.id === id).text)} ✕</button>`).join("")}</div>`).join("")}
      <p><button class="primary" id="sub" ${R.tasks.every(t => placed(t.id)) ? "" : "disabled"}>执行</button></p>`);
      app.querySelectorAll("[data-t]").forEach(b => b.onclick = () => { pick = b.dataset.t; draw(); });
      app.querySelectorAll("[data-w]").forEach(d => d.onclick = e => { if (pick && e.target === d || pick && e.target.classList.contains("muted")) { waves[+d.dataset.w].push(pick); pick = null; draw(); } });
      app.querySelectorAll("[data-rm]").forEach(b => b.onclick = e => { e.stopPropagation(); waves.forEach(w => { const i = w.indexOf(b.dataset.rm); if (i > -1) w.splice(i, 1); }); draw(); });
      $("#sub").onclick = () => { const at = {}; waves.forEach((w, k) => w.forEach(id => at[id] = k));
        const broken = R.tasks.filter(t => (t.deps || []).some(d => at[d] >= at[t.id]));
        const used = new Set(Object.values(at)).size; const ok = !broken.length && used <= R.best;
        $("#sub").remove(); done(ok);
        nextBtn(broken.length ? `❌ 卡住了：「${broken.map(t => esc(t.text)).join("」「")}」开始时，它依赖的任务还没完成。`
          : ok ? `✅ ${used} 轮完成，已经是最优。互不依赖的任务并行，节省了时间。` : `⚠️ 能跑通，但用了 ${used} 轮，最优是 ${R.best} 轮。试试把互不依赖的任务放进同一轮。`, ok); }; };
    draw();
  }
  function judge(R, done) {
    const ans = {}; const L3 = { trust: "可信", check: "要核实", reject: "不可信" };
    const draw = () => { h(head(esc(R.context)) + R.claims.map((c, k) => `<div class="card"><p>${esc(c.text)}</p><div class="row">${Object.keys(L3).map(a => `<button data-c="${k}" data-a="${a}" class="${ans[k] === a ? "sel" : ""}">${L3[a]}</button>`).join("")}</div></div>`).join("")
      + `<p><button class="primary" id="sub" ${Object.keys(ans).length === R.claims.length ? "" : "disabled"}>提交判断</button></p>`);
      app.querySelectorAll("[data-c]").forEach(b => b.onclick = () => { ans[b.dataset.c] = b.dataset.a; draw(); });
      $("#sub").onclick = () => { let n = 0; app.querySelectorAll("[data-c]").forEach(b => { b.disabled = true; const c = R.claims[+b.dataset.c];
          if (b.dataset.a === c.answer) b.classList.add("ok"); else if (ans[b.dataset.c] === b.dataset.a) b.classList.add("bad"); });
        R.claims.forEach((c, k) => { if (ans[k] === c.answer) n++; });
        const ok = n === R.claims.length; $("#sub").remove(); done(ok);
        nextBtn(`${ok ? "✅" : "❌"} 判断对了 ${n}/${R.claims.length}。<br>` + R.claims.map(c => `· ${L3[c.answer]}：${esc(c.why)}`).join("<br>"), ok); }; };
    draw();
  }
  function finish() {
    const total = L.rounds.length, s = good === total ? 3 : good >= Math.ceil(total / 2) ? 2 : good ? 1 : 0;
    if (!P[L.id] || s > P[L.id].stars) { P[L.id] = { stars: s, at: Date.now() }; save(); } stars();
    const nx = C.levels[i + 1];
    h(`<h1>${"⭐".repeat(s) || "再试一次"}</h1><p>答对 ${good}/${total} 回合。</p>
    <div class="card"><b>真实的 AI 是这样做的</b><p>${esc(L.real)}</p></div>
    <div class="row" style="margin-top:14px"><button id="again">再玩一次</button>${nx ? `<button class="primary" id="nxl">下一关：${esc(nx.title)}</button>` : ""}<button id="back">返回关卡</button></div>`);
    $("#again").onclick = () => play(i); $("#back").onclick = home; if (nx) $("#nxl").onclick = () => play(i + 1);
  }
}
$("#home").onclick = e => { e.preventDefault(); home(); };
async function load() {
  if (location.protocol.startsWith("http")) try { const r = await fetch("catalog.json", { cache: "no-store" }); if (r.ok) C = await r.json(); } catch {}
  if (!C) { app.textContent = "关卡索引加载失败。"; return; } home();
}
load();
})();
