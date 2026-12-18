/* Shared learning flow; design preview keeps independent progress and navigation. */
const production = Boolean(window.AI_ENGLISH_PRODUCTION);
const assetBase = production ? "" : "../";
let currentCatalog = window.AI_ENGLISH_CATALOG || { scenes: [] };
let scenes = (currentCatalog.scenes || []).filter(s => s.englishLines?.length);
const root = document.querySelector("#workspace");
const names = { guided:"分步学习：每一步只做一件事，适合第一次学习。", library:"课程目录：自由选场景、听句子、隐藏翻译，适合自主学习。", recall:"回忆练习：先回忆再看答案，适合已有基础的复习。" };
const clean = value => String(value || "").replace(/[\p{Extended_Pictographic}\uFE0F\u200D]/gu,"").replace(/\s+([,.?])/g,"$1").trim();
const escape = value => clean(value).replace(/[&<>"']/g, c => ({ "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;" }[c]));
const goals = { coffee:"学会点一杯咖啡，并说明堂食或带走。", directions:"学会询问位置，并听懂简单的方向。", hotel:"学会办理入住，询问酒店信息。", restaurant:"学会点餐，并请服务员结账。", emergency:"学会说明自己遇到的困难，寻求帮助。" };
const progressKey = production ? "ai-english-progress-v1" : "ai-english-design-preview-progress";
let completed = {};
try { completed = JSON.parse(localStorage.getItem(progressKey) || "{}"); } catch {}
let concept = "guided", selected = scenes[0], phase = 0, line = 0, revealed = false, lesson = false, query = "", hideTranslations = false, deck = [], remembered = 0, total = 0;
let activeCategory = "all";
function courseCategories() {
  return (currentCatalog.categories || [{id:"other",name:"其他"}])
    .filter(c => scenes.some(s => (s.category || "other") === c.id));
}
const btn = (text,action,primary=false) => `<button class="btn${primary?" primary":""}" data-action="${action}">${text}</button>`;
const goal = s => goals[s.id] || `学会在「${clean(s.title)}」中使用 ${s.englishLines.length} 句常用表达。`;
function notify(text) { const el=document.querySelector("#status"); el.textContent=text;clearTimeout(notify.timer);notify.timer=setTimeout(()=>el.textContent="",4000); }
let playingAudio = null;
let restoreAudioButton = null;
let speechMode = "normal";
function stopAudio() {
  if (playingAudio) { playingAudio.pause(); playingAudio.src = ""; playingAudio = null; }
  if (restoreAudioButton) { restoreAudioButton(); restoreAudioButton = null; }
}
async function speak(text, button) {
  stopAudio();
  window.speechSynthesis?.cancel();
  let source;
  for (const scene of scenes) {
    const index = scene.englishLines.findIndex(line => clean(line) === clean(text));
    if (index >= 0 && scene.audioLines?.[index]?.[speechMode]) {
      source = scene.audioLines[index][speechMode];
      break;
    }
  }
  if (!source) { notify("这句的英语音频暂时不可用，请加载新课程或刷新后重试。"); return; }
  const audio = new Audio(assetBase + source);
  playingAudio = audio;
  const original = button?.textContent;
  restoreAudioButton = () => { if (button) button.textContent = original; };
  if (button) button.textContent = "正在加载音频…";
  audio.onplaying = () => { if (playingAudio === audio && button) button.textContent = "正在播放…"; };
  audio.onended = () => { if (playingAudio === audio) stopAudio(); };
  audio.onerror = () => {
    if (playingAudio === audio) { stopAudio(); notify("音频加载失败，请再点一次重试。"); }
  };
  try { await audio.play(); }
  catch { if (playingAudio === audio) { stopAudio(); notify("播放未能开始，请再次点击播放按钮。"); } }
}
function save() { completed[selected.id]=true;window.trackEnglish?.("lesson_complete", selected.id);try{localStorage.setItem(progressKey,JSON.stringify(completed));}catch{notify("浏览器未允许保存，本次完成状态只在当前页面保留。");} }
function focusHeading(){ root.querySelector("h1,h2")?.setAttribute("tabindex","-1");root.querySelector("h1,h2")?.focus({preventScroll:true}); }
function summary(s){return `<span class="tag">${s.englishLines.length} 句对话，约 ${s.minutes} 分钟</span>`;}
function tip(s){return `<aside class="phrase-tip"><strong>${escape(s.tipTitle||"常用表达")}</strong><p>${escape(s.tipBody||s.finding)}</p></aside>`;}
function picture(s,cls="scene-picture"){return s.image?`<img class="${cls}" src="${assetBase}${escape(s.image)}" alt="${escape(s.imageAlt||s.title)}" ${cls==="scene-picture"?"":'loading="lazy"'}>`:"";}
function dialogue(s,hide=false){return `<div class="dialogue">${s.englishLines.map((text,i)=>`<div class="dialogue-row"><div><p class="english" lang="en">${escape(text)}</p>${hide?"":`<p class="translation">${escape(s.chineseLines[i])}</p>`}<p class="note">${escape(s.notes[i])}</p></div><button class="btn" data-action="speak" data-index="${i}">听第 ${i+1} 句</button></div>`).join("")}</div>`;}
function home(){
  const next=scenes.find(s=>!completed[s.id])||scenes[0];
  const term = query.trim().toLowerCase();
  const filtered=scenes.filter(s=>term
    ? clean([s.title,...s.englishLines,...s.chineseLines,...(s.notes || [])].join(" ")).toLowerCase().includes(term)
    : activeCategory === "all" || (s.category || "other") === activeCategory);
  const groups = courseCategories().map(c => ({
    ...c, scenes: filtered.filter(s => (s.category || "other") === c.id),
  })).filter(c => c.scenes.length);
  const rows = list => list.map(s=>`<article class="course-row">${picture(s)}<div><h3>${escape(s.title)}</h3><p>${escape(goal(s))}</p>${summary(s)} ${completed[s.id]?'<span class="completion">已完成练习</span>':""}</div><button class="btn" data-action="start" data-id="${escape(s.id)}">${completed[s.id]?"重练":"学习"}</button></article>`).join("");
  return `<div class="intro"><h1>今天，学会一个场景。</h1><p>选一课，听一句、跟读一句，再试着不看英文说出来。</p></div>
    <section class="recommend">${picture(next)}<div class="recommend-copy"><span class="small">${completed[next.id]?"再练一遍":"从这里开始"}</span><h2>${escape(next.title)}</h2><p>${escape(goal(next))}</p><div class="routine"><span><b>1</b>看懂对话</span><span><b>2</b>逐句跟读</span><span><b>3</b>回忆自测</span></div><div class="actions"><button class="btn primary" data-action="start" data-id="${escape(next.id)}">${completed[next.id]?"重新练习":"开始这一课"}</button>${summary(next)}</div></div></section>
    <section aria-labelledby="browse-heading">
    <div class="section-head"><h2 id="browse-heading">按场景找课程</h2><label class="search-row"><span class="small">搜索全部场景</span><input type="search" id="search" value="${escape(query)}" placeholder="例如：酒店、passport"></label></div>
    <div class="category-filters" role="group" aria-label="场景分类">
    ${[{id:"all",name:"全部"},...courseCategories()].map(c=>`<button class="category-button" data-action="category" data-category="${c.id}" aria-pressed="${!term && activeCategory===c.id}">${escape(c.name)} <span>${c.id==="all"?scenes.length:scenes.filter(s=>(s.category||"other")===c.id).length}</span></button>`).join("")}
    </div>
    <p class="browse-summary small" role="status" aria-live="polite">${term?`全站搜索“${escape(query.trim())}”，找到 ${filtered.length} 个场景`:`${escape(activeCategory==="all"?"全部场景":courseCategories().find(c=>c.id===activeCategory)?.name || "其他")}，共 ${filtered.length} 个场景`}</p>
    ${groups.map(c=>`<section class="course-group" aria-label="${escape(c.name)}"><h3 class="group-heading">${escape(c.name)}</h3><div class="course-list">${rows(c.scenes)}</div></section>`).join("")}
    ${filtered.length?"":'<div class="empty"><h3>没有找到这个场景</h3><p>搜索覆盖全部分类。试试“咖啡”或“酒店”，也可以清空搜索。</p><button class="link-btn" data-action="clear">查看全部场景</button></div>'}
    </section>`;
}
function lessonPage(){
  if(phase===3) return `<div class="result"><span class="success">本课练习已完成</span><h1>你练完了「${escape(selected.title)}」。</h1><p class="muted">下面这些句子，你已经听过、跟读并尝试回忆。下次再练一遍，会更熟悉。</p><ul>${selected.englishLines.map(t=>`<li lang="en">${escape(t)}</li>`).join("")}</ul><p class="small">这是练习完成记录，不代表发音评分或已经完全掌握。进度保存在当前浏览器中。</p><div class="actions">${btn("返回课程","home",true)}${btn("重新练习","restart")}</div></div>`;
  let content="";
  if(phase===0)content=`<h2>先看懂这段对话</h2><p>${escape(goal(selected))} 对照中文理解意思，不用急着记住。</p>${dialogue(selected)}${tip(selected)}<div class="actions">${btn("看懂了，开始跟读","next-phase",true)}</div>`;
  if(phase===1)content=`<h2>听一句，再跟着读一句</h2><p>点击“听这句”，然后自己读出声。觉得还不顺，可以再听一遍。</p><div class="focus-line"><p class="english" lang="en">${escape(selected.englishLines[line])}</p><p class="translation">${escape(selected.chineseLines[line])}</p>${btn("听这句","speak-current")}<p class="note">${escape(selected.notes[line])}</p></div><p class="learn-counter">第 ${line+1} / ${selected.englishLines.length} 句</p><div class="actions">${btn(line===selected.englishLines.length-1?"跟读完了，开始回忆":"我读过了，下一句","next-line",true)}${line>0?btn("上一句","previous-line"):""}</div>`;
  if(phase===2)content=`<h2>不看英文，试着说出来</h2><p>根据下面的中文，用英文说出这句话。不确定也没关系，点击按钮对照答案。</p><p class="recall-prompt">${escape(selected.chineseLines[line])}</p>${revealed?`<div class="revealed"><p class="english" lang="en">${escape(selected.englishLines[line])}</p><p class="note">${escape(selected.notes[line])}</p>${btn("再听一遍","speak-current")}</div><div class="actions">${btn("说出来了","self-remember",true)}${btn("还不熟，再跟读","self-repeat")}</div>`:btn("查看英文，对照一下","reveal",true)}<p class="learn-counter">回忆第 ${line+1} / ${selected.englishLines.length} 句。按自己的情况选择，不做自动评分。</p>`;
  return `<button class="btn quiet back" data-action="home">返回课程</button><div class="lesson-head"><h1>${escape(selected.title)}</h1>${summary(selected)}</div>
    <ol class="stepper" aria-label="本课学习步骤">${["看懂对话","逐句跟读","回忆自测"].map((name,i)=>`<li><button data-action="phase" data-phase="${i}" ${phase===i?'aria-current="step"':""}>${i+1}. ${name}</button></li>`).join("")}</ol>
    <div class="lesson-grid"><div>${picture(selected)}<p class="caption">${escape(selected.imageAlt)}</p><a class="link-btn" href="${assetBase}${escape(selected.source)}">查看原始资料</a></div><section class="lesson-content">${content}</section></div>`;
}
function library(){
  const filtered=scenes.filter(s=>s.title.includes(query));
  return `<div class="directory"><aside><h2>场景课程</h2><label for="search">查找场景</label><input id="search" type="search" value="${escape(query)}" placeholder="例如：咖啡"><nav aria-label="课程列表">${filtered.map(s=>`<button data-action="choose" data-id="${escape(s.id)}" ${selected.id===s.id?'aria-current="page"':""}>${escape(s.title)}<small>${s.englishLines.length} 句对话 ${completed[s.id]?"（练过）":""}</small></button>`).join("")}</nav>${filtered.length?"":'<p class="small">没有匹配的场景。</p><button class="link-btn" data-action="clear">清空搜索</button>'}</aside>
    <section><div class="library-head"><div>${summary(selected)}<h1>${escape(selected.title)}</h1><p class="muted">${escape(goal(selected))}</p></div>${picture(selected)}</div><p class="muted">听一句，自己跟读一句。想检查记忆时，可以隐藏中文翻译。</p><div class="actions" style="margin:16px 0">${btn(hideTranslations?"显示中文翻译":"隐藏中文翻译","toggle-translation")}</div>${dialogue(selected,hideTranslations)}${tip(selected)}<div class="actions">${btn(completed[selected.id]?"再标记一次练过":"这课我练过了","mark",true)}<a class="btn" href="${assetBase}${escape(selected.source)}">查看原始资料</a></div>${completed[selected.id]?'<p class="completion" style="margin-top:12px">已记录练习完成。这不代表自动评估掌握程度。</p>':""}</section></div>`;
}
function setupDeck(id="all"){deck=scenes.filter(s=>id==="all"||s.id===id).flatMap(s=>s.englishLines.map((en,i)=>({scene:s,en,zh:s.chineseLines[i],note:s.notes[i]})));total=deck.length;remembered=0;revealed=false;}
let deckFilter="all";
function recall(){
  if(!deck.length)return `<div class="result"><span class="success">本轮复习已完成</span><h1>你回忆了 ${remembered} 句英文。</h1><p class="muted">“再练一次”的句子会回到队列后面，直到你自己确认记住为止。</p><div class="actions">${btn("重新复习","new-deck",true)}${btn("去学完整场景","go-guided")}</div></div>`;
  const item=deck[0];
  return `<div class="recall-layout"><div class="intro"><h1>试着用英文说出来。</h1><p>先看中文回忆，翻开答案对照，再决定要不要多练一次。</p></div><div class="recall-top"><label><span class="small">复习范围 </span><select id="deck-filter" aria-label="复习范围"><option value="all">全部场景</option>${scenes.map(s=>`<option value="${escape(s.id)}" ${deckFilter===s.id?"selected":""}>${escape(s.title)}</option>`).join("")}</select></label><span class="small">记住了 ${remembered} / ${total} 句</span></div>
    <section class="memory-sheet"><span class="small">${escape(item.scene.title)}</span><h2>${escape(item.zh)}</h2>${revealed?`<div class="revealed"><p class="english" lang="en">${escape(item.en)}</p><p class="note">${escape(item.note)}</p>${btn("听英文","speak-deck")}</div><div class="actions">${btn("记住了，下一句","remember",true)}${btn("再练一次","repeat")}</div>`:`<p class="muted" style="margin-top:12px">先自己说一遍，再查看答案。</p><div class="actions">${btn("查看英文答案","reveal",true)}</div>`}</section><p class="small" style="margin-top:20px">不会这句？先打开完整场景，理解上下文再回来。</p><button class="link-btn" data-action="study-deck">学习「${escape(item.scene.title)}」</button></div>`;
}
function render(){
  stopAudio();
  document.querySelectorAll("[data-concept]").forEach(a=>{if(a.dataset.concept===concept)a.setAttribute("aria-current","page");else a.removeAttribute("aria-current");});
  const designNote = document.querySelector("#designNote");
  if (designNote) designNote.textContent=names[concept];
  if(!scenes.length){root.innerHTML='<div class="empty"><h1>还没有可学习的课程</h1><p>请先添加场景资料并生成课程索引，然后重新打开这个页面。</p></div>';return;}
  root.innerHTML=concept==="guided"?(lesson?lessonPage():home()):concept==="library"?library():recall();
  if (currentCatalog.speech && (lesson && phase < 3 || concept === "recall" && deck.length)) {
    const controls = document.createElement("div");
    controls.className = "actions";
    controls.setAttribute("aria-label", "播放速度");
    for (const [mode,label] of [["normal","正常速度"],["slow","慢速跟读"]]) {
      const button = document.createElement("button");
      button.className = "btn";
      button.textContent = label;
      button.setAttribute("aria-pressed", String(speechMode === mode));
      button.addEventListener("click", () => { speechMode = mode; render(); });
      controls.append(button);
    }
    const note = document.createElement("span");
    note.className = "small";
    note.textContent = "MaaS 英语音频";
    controls.append(note);
    const target = root.querySelector(".lesson-content,.recall-layout");
    target?.prepend(controls);
  }
}
function route(){
  const requested=location.hash.slice(1);
  concept=names[requested]&&(!production||requested!=="library")?requested:"guided";lesson=false;query="";
  if(concept==="recall")setupDeck(deckFilter);
  render();
}
root.addEventListener("input",e=>{
  if(e.target.id!=="search")return;query=e.target.value;const pos=e.target.selectionStart;render();const input=root.querySelector("#search");input.focus();if(input.type!=="search")input.setSelectionRange(pos,pos);
});
root.addEventListener("change",e=>{if(e.target.id==="deck-filter"){deckFilter=e.target.value;setupDeck(deckFilter);render();}});
root.addEventListener("click",e=>{
  const target=e.target.closest("[data-action]");if(!target)return;
  const action=target.dataset.action;
  if(action==="category"){
    activeCategory=target.dataset.category;query="";render();
    root.querySelector(`[data-category="${activeCategory}"]`)?.focus({preventScroll:true});
    return;
  }
  if(action==="speak"){speak(selected.englishLines[Number(target.dataset.index)],target);return;}
  if(action==="speak-current"){speak(selected.englishLines[line],target);return;}
  if(action==="speak-deck"){speak(deck[0].en,target);return;}
  if(action==="start"){selected=scenes.find(s=>s.id===target.dataset.id);window.trackEnglish?.("lesson_start", selected.id);lesson=true;phase=0;line=0;revealed=false;query="";}
  if(action==="home")lesson=false;
  if(action==="restart"){window.trackEnglish?.("lesson_start", selected.id);phase=0;line=0;revealed=false;}
  if(action==="phase"){phase=Number(target.dataset.phase);line=0;revealed=false;}
  if(action==="next-phase"){phase++;line=0;revealed=false;}
  if(action==="next-line"){line++;if(line>=selected.englishLines.length){phase=2;line=0;}revealed=false;}
  if(action==="previous-line")line=Math.max(0,line-1);
  if(action==="reveal")revealed=true;
  if(action==="self-repeat"){notify("先跟读这一句，再试一次回忆。");speak(selected.englishLines[line]);revealed=false;}
  if(action==="self-remember"){line++;revealed=false;if(line>=selected.englishLines.length){save();phase=3;}}
  if(action==="choose")selected=scenes.find(s=>s.id===target.dataset.id);
  if(action==="toggle-translation")hideTranslations=!hideTranslations;
  if(action==="mark"){save();notify("已记录：你练过这一课。");}
  if(action==="clear"){query="";activeCategory="all";}
  if(action==="remember"){deck.shift();remembered++;revealed=false;}
  if(action==="repeat"){deck.push(deck.shift());revealed=false;notify("已放到后面，稍后再练这句。");}
  if(action==="new-deck")setupDeck(deckFilter);
  if(action==="go-guided"){location.hash="guided";return;}
  if(action==="study-deck"){selected=deck[0].scene;window.trackEnglish?.("lesson_start", selected.id);concept="guided";lesson=true;phase=0;line=0;revealed=false;history.replaceState(null,"","#guided");}
  render();focusHeading();
});
window.addEventListener("hashchange",()=>{stopAudio();window.speechSynthesis?.cancel();route();});
route();

// Check for new data without replacing the lesson the learner is working on.
let pendingCatalog = null;
let checkingCatalog = false;
function showCatalogTime() {
  const time = document.querySelector("#catalog-time");
  if (!time || !currentCatalog.generatedAt) return;
  const date = new Date(currentCatalog.generatedAt);
  time.textContent = `课程更新于 ${date.toLocaleString("zh-CN", { hour12: false })}`;
}
function catalogVersion(catalog) {
  return catalog.version || JSON.stringify(catalog.scenes);
}
async function checkCatalogUpdate() {
  if (!production || location.protocol === "file:" || checkingCatalog) return;
  checkingCatalog = true;
  try {
    const response = await fetch("catalog.json", { cache: "no-store" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const next = await response.json();
    if (!Array.isArray(next.scenes) || !next.scenes.every(s =>
      typeof s.id === "string" && Array.isArray(s.englishLines) &&
      Array.isArray(s.chineseLines) && s.englishLines.length === s.chineseLines.length
    )) throw new Error("Invalid catalog");
    if (catalogVersion(next) === catalogVersion(currentCatalog)) return;
    pendingCatalog = next;
    const count = next.scenes.filter(s => !scenes.some(old => old.id === s.id)).length;
    document.querySelector("#update-message").textContent =
      count ? `有 ${count} 个新场景可以学习。当前练习不会被打断。` : "课程资料已更新。当前练习不会被打断。";
    document.querySelector("#catalog-update").hidden = false;
  } catch (error) {
    // Keep the last good catalog if offline or publication failed.
    console.warn("课程更新暂时不可用，保留当前课程：", error.message);
  } finally {
    checkingCatalog = false;
  }
}
if (production) {
  showCatalogTime();
  document.querySelector("#apply-update").addEventListener("click", () => {
    if (!pendingCatalog) return;
    currentCatalog = pendingCatalog;
    scenes = currentCatalog.scenes.filter(s => s.englishLines.length);
    window.AI_ENGLISH_CATALOG = currentCatalog;
    pendingCatalog = null;
    selected = scenes.find(s => s.id === selected?.id) || scenes[0];
    lesson = false;
    phase = 0;
    line = 0;
    revealed = false;
    if (concept === "recall") {
      if (!scenes.some(s => s.id === deckFilter)) deckFilter = "all";
      setupDeck(deckFilter);
    }
    document.querySelector("#catalog-update").hidden = true;
    showCatalogTime();
    render();
    focusHeading();
    notify("课程已更新，原有完成记录已保留。");
  });
  setInterval(checkCatalogUpdate, 60 * 60 * 1000);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible") checkCatalogUpdate();
  });
}
