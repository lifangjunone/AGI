/* 出口成章：hash 路由的纯静态学习站。HTTP 下读取最新 catalog.json，file:// 用 catalog-data.js。 */
(async function(){
const root=document.querySelector("#workspace");
let C=window.WENCAI_CATALOG||{stories:[],phrases:[],drills:[],categories:[]};
if(location.protocol!=="file:"){try{const r=await fetch("catalog.json",{cache:"no-store"});if(r.ok)C=await r.json();}catch(e){console.warn("使用离线索引",e);}}
const KEY="wencai-progress-v1";
let P={};try{P=JSON.parse(localStorage.getItem(KEY)||"{}");}catch{}
P.stories??={};P.drills??={};P.phrases??={};
const save=()=>{localStorage.setItem(KEY,JSON.stringify(P));syncKnown();};
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const byId=(arr,id)=>arr.find(x=>x.id===id);
const catName=id=>(byId(C.categories,id)||{}).name||id;
const credTag=c=>`<span class="tag ${/传说|无载/.test(c)?"legend":"history"}">${esc(c)}</span>`;
let filter="all";
document.querySelector("#catalog-time").textContent=C.generatedAt?`课程更新于 ${new Date(C.generatedAt).toLocaleString("zh-CN")}`:"";
function syncKnown(){const el=document.querySelector("#known-count");if(el)el.textContent=Object.values(P.phrases).filter(v=>v==="known").length;}
syncKnown();

function nav(cur){document.querySelectorAll("[data-nav]").forEach(a=>a.toggleAttribute("aria-current",a.dataset.nav===cur));}
function home(){
  nav("home");
  const d=byId(C.drills,"snow-flour")||C.drills[0];
  const story=C.stories.find(s=>s.drill===d.id)||C.stories[0];
  const move=(story?.phrases||[]).map(id=>byId(C.phrases,id)).find(Boolean)||C.phrases[0];
  root.innerHTML=`<section class="show-head">
    <div class="round"><span>今日</span><b>01</b></div>
    <div><p>${esc(catName(d.category))} · ${esc(d.situation)}</p><h1>这句话，<br>你怎么接？</h1></div>
    <aside><span>本局目标</span><b>不扫兴，还显得会说话</b></aside>
  </section>
  <section class="stage" aria-labelledby="scene-title">
    <div class="stage-lights" aria-hidden="true"></div>
    <div class="person colleague" aria-hidden="true"><span class="head"></span><span class="body"></span><small>同事</small></div>
    <div class="scene"><p id="scene-title">办公室窗边 · 今年第一场雪</p><blockquote>${esc(d.line)}</blockquote></div>
    <div class="person you" aria-hidden="true"><span class="head"></span><span class="body"></span><small>你</small></div>
  </section>
  <section class="answer-zone" aria-labelledby="answer-title">
    <div class="answer-intro"><span>轮到你了</span><h2 id="answer-title">先凭直觉接一句</h2><p>没有标准答案。选一个你真会说出口的，或者自己写。</p></div>
    <div class="answer-options" role="group" aria-label="接话选项">
      <button class="answer" data-kind="honest"><span>A</span><b>“确实，白花花一片。”</b></button>
      <button class="answer" data-kind="clever"><span>B</span><b>“面粉也挺像，不过更像漫天柳絮。”</b></button>
      <button class="answer" data-kind="showoff"><span>C</span><b>“你应该说‘未若柳絮因风起’。”</b></button>
    </div>
    <button class="write-own" id="write-own">我想自己接一句</button>
    <div class="own-box hidden" id="own-box"><label for="own-answer">你的接话</label><textarea id="own-answer" placeholder="写一句你会自然说出口的话"></textarea><button id="submit-own">就这么说</button></div>
  </section>
  <section class="home-reveal hidden" id="home-reveal" aria-live="polite">
    <div class="result-strip"><span id="result-mark"></span><p id="result-copy"></p></div>
    <div class="challenger">
      <div class="portrait" aria-hidden="true"><span class="hair"></span><span class="face"></span><span class="robe"></span><i>谢</i></div>
      <div class="challenger-copy"><p>古人踢馆 · ${esc(story?.people?.split("、").pop()||"高手")}</p><h2>她只换了一个比喻，<br>就被记了一千六百年。</h2><blockquote>${esc(move.text)}</blockquote><small>${esc(story?.skill?.body||move.meaning)}</small><a href="#story/${esc(story?.id)}">听完这个故事</a></div>
    </div>
    <div class="move-card">
      <div class="card-face"><span>今日话术牌</span><b>${esc(story?.skill?.name||"先认下，再升级")}</b><p>“你这个说法也挺像。<br>不过不如说是……”</p><small>${esc(move.scene)}</small></div>
      <div class="card-action"><p><b>你学到的不是一句诗，</b><br>而是一种不让人难堪的接话方式。</p><button id="collect-card">${P.phrases[move.id]==="known"?"已收进牌库":"收下这张牌"}</button><span id="collect-status" role="status"></span></div>
    </div>
    <a class="next-round" href="#drill/${esc(C.drills.find(x=>x.id==="weight-rescue")?.id||C.drills[1]?.id)}">下一局：朋友说自己胖了，该怎么接？</a>
  </section>`;
  bindHome(d,move);
}
function bindHome(d,move){
  const reveal=root.querySelector("#home-reveal"),mark=root.querySelector("#result-mark"),copy=root.querySelector("#result-copy");
  const feedback={honest:["接住了","没有扫兴。再添一点动态，画面会更活。"],clever:["漂亮！","你本能地用了高手的招：先认下，再升级。"],showoff:["诗对，话凉","问题不在诗句，而在“你应该”。接话不是纠错，先给对方留住面子。"],own:["有自己的话","这才是练习的意义：先说出自己的版本，再看高手如何处理。"]};
  function show(kind,answer){root.querySelectorAll(".answer").forEach(b=>{const on=b.dataset.kind===kind;b.classList.toggle("selected",on);b.setAttribute("aria-pressed",String(on));});[mark.textContent,copy.textContent]=feedback[kind];P.drills[d.id]={at:Date.now(),answer};save();reveal.classList.remove("hidden");reveal.scrollIntoView({behavior:matchMedia("(prefers-reduced-motion: reduce)").matches?"auto":"smooth",block:"start"});}
  root.querySelectorAll(".answer").forEach(b=>b.onclick=()=>show(b.dataset.kind,b.innerText));
  root.querySelector("#write-own").onclick=()=>{root.querySelector("#own-box").classList.remove("hidden");root.querySelector("#own-answer").focus();};
  root.querySelector("#submit-own").onclick=()=>{const a=root.querySelector("#own-answer");if(!a.value.trim()){a.setAttribute("aria-invalid","true");a.focus();return;}a.removeAttribute("aria-invalid");show("own",a.value);};
  root.querySelector("#collect-card").onclick=e=>{P.phrases[move.id]="known";save();e.currentTarget.disabled=true;e.currentTarget.textContent="已收进牌库";root.querySelector("#collect-status").textContent=`“${move.text}”已收集。`;};
}
function stories(){
  nav("stories");
  root.innerHTML=`<section class="page-head"><p>古人高手</p><h1>看高手，怎么把一句话接活。</h1><span>每则有出处、有笑点，也有今天仍能复用的接话招法。</span></section><div class="grid">${C.stories.map(s=>`
   <a class="card" href="#story/${s.id}">${credTag(s.credibility)}${P.stories[s.id]?'<span class="done">✓ 已读</span>':""}<h3>${esc(s.title)}</h3><p class="src">${esc(s.people||"")} · 学一招：${esc(s.skill.name)}</p></a>`).join("")}</div>`;
}
function story(id){
  const s=byId(C.stories,id);if(!s)return stories();nav("stories");
  P.stories[id]=Date.now();save();
  const ph=(s.phrases||[]).map(p=>byId(C.phrases,p)).filter(Boolean);
  root.innerHTML=`<a class="back" href="#stories">返回古人高手</a><article class="story-sheet"><h1>${esc(s.title)}</h1>${credTag(s.credibility)}<span class="src">出处：${esc(s.source)}</span>
  ${s.paragraphs.map(p=>`<p>${esc(p)}</p>`).join("")}
  ${s.quote?`<div class="quote">${esc(s.quote)}</div>`:""}
  <h2>好笑在哪</h2><ul>${(s.whyFunny||[]).map(x=>`<li>${esc(x)}</li>`).join("")}</ul>
  <div class="box skill"><h3>能学到的招：${esc(s.skill.name)}</h3><p>${esc(s.skill.body)}</p></div>
  ${ph.length?`<h2>相关名句</h2>${ph.map(phraseCard).join("")}`:""}
  ${s.drill?`<a class="btn" href="#drill/${s.drill}">马上试着接一句</a>`:""}</article>`;
  bindPhrase();
}
function phraseCard(p){
  const st=P.phrases[p.id];
  return `<div class="box phrase"><span class="tag">${esc(catName(p.category))}</span><div class="text">${esc(p.text)}</div><div class="src">${esc(p.source)}</div>
  <dl><dt>意思</dt><dd>${esc(p.meaning)}</dd><dt>什么时候用</dt><dd>${esc(p.scene)}</dd>${p.avoid?`<dt>别这么用</dt><dd>${esc(p.avoid)}</dd>`:""}${p.example?`<dt>示范</dt><dd>"${esc(p.example)}"</dd>`:""}${p.tip?`<dt>技巧</dt><dd>${esc(p.tip)}</dd>`:""}${p.note?`<dt>注</dt><dd>${esc(p.note)}</dd>`:""}</dl>
  <div><button class="btn ${st==="known"?"":"ghost"}" data-ph="${p.id}" data-v="known">${st==="known"?"✓ 会用了":"会用了"}</button><button class="btn ${st==="learning"?"":"ghost"}" data-ph="${p.id}" data-v="learning">${st==="learning"?"✓ 还不会用":"还不会用"}</button></div></div>`;
}
function bindPhrase(){root.querySelectorAll("[data-ph]").forEach(b=>b.onclick=()=>{P.phrases[b.dataset.ph]=b.dataset.v;save();route();});}
function filters(list){
  const used=C.categories.filter(c=>list.some(x=>x.category===c.id));
  return `<div class="filters">${[{id:"all",name:"全部"},...used].map(c=>`<button data-f="${c.id}" aria-pressed="${filter===c.id}">${esc(c.name)} <small>${c.id==="all"?list.length:list.filter(x=>x.category===c.id).length}</small></button>`).join("")}</div>`;
}
function bindFilter(){root.querySelectorAll("[data-f]").forEach(b=>b.onclick=()=>{filter=b.dataset.f;route();});}
function phrases(){
  nav("phrases");
  const list=C.phrases.filter(p=>filter==="all"||p.category===filter);
  root.innerHTML=`<section class="page-head"><p>话术牌</p><h1>不是背下来，是在合适的时候拿得出来。</h1><span>按聊天场景找一句；标记“还不会用”的牌会进入复习。</span><a href="#review">抽查一张</a></section>${filters(C.phrases)}<div class="phrase-grid">${list.map(phraseCard).join("")}</div>`;
  bindFilter();bindPhrase();
}
function drills(){
  nav("drills");
  const list=C.drills.filter(d=>filter==="all"||d.category===filter);
  root.innerHTML=`<section class="page-head"><p>练习册</p><h1>真实场景里，先说出自己的版本。</h1><span>不追标准答案。能自然说出口，才算真的会用。</span></section>${filters(C.drills)}<div class="grid drill-grid">${list.map(d=>`
  <a class="card" href="#drill/${d.id}"><span class="tag">${esc(catName(d.category))}</span><span class="tag">${d.type==="choice"?"选择题":"开放题"}</span>${P.drills[d.id]?'<span class="done">✓</span>':""}<h3>${esc(d.title)}</h3><p class="src">${esc(d.line)}</p></a>`).join("")}</div>`;
  bindFilter();
}
function drill(id){
  const d=byId(C.drills,id);if(!d)return drills();nav("drills");
  const hints=(d.hints||[]).map(h=>byId(C.phrases,h)).filter(Boolean);
  const pit=d.pitfalls?.length?`<div class="box warn"><h3>⚠️ 反面教材</h3><ul>${d.pitfalls.map(x=>`<li>${esc(x)}</li>`).join("")}</ul></div>`:"";
  const idx=C.drills.indexOf(d),next=C.drills[idx+1];
  const nextBtn=next?`<a class="btn ghost" href="#drill/${next.id}">下一题 →</a>`:"";
  let body;
  if(d.type==="choice"){
    body=`${d.choices.map(c=>`<button class="choice" data-k="${c.key}"><b>${c.key}.</b> ${esc(c.text)}<div class="why hidden src"></div></button>`).join("")}<div id="after" class="hidden">${pit}${nextBtn}</div>`;
  }else{
    body=`${d.steps?`<ol class="steps">${d.steps.map(s=>`<li>${esc(s)}</li>`).join("")}</ol>`:""}<p><b>任务：</b>${esc(d.task||"")}</p>
    ${hints.length?`<details class="box"><summary>想不出来？看可用的句子</summary>${hints.map(h=>`<p><b>${esc(h.text)}</b>（${esc(h.source)}）<br><span class="src">${esc(h.meaning)}</span></p>`).join("")}</details>`:""}
    <textarea id="ans" placeholder="在这里写下你会怎么接（也可以只在心里说一遍）">${esc(P.drills[id]?.answer||"")}</textarea>
    <button class="btn" id="reveal">我说好了，看示范</button>
    <div id="after" class="hidden"><h2>示范</h2>${d.demos.map(m=>`<div class="box"><span class="tag">${esc(m.style)}</span><p><b>"${esc(m.text)}"</b></p><p class="src">${esc(m.why)}</p></div>`).join("")}${pit}${nextBtn}</div>`;
  }
  root.innerHTML=`<a class="back" href="#drills">返回练习册</a><article class="drill-room"><span class="tag">${esc(catName(d.category))}</span><h1>${esc(d.title)}</h1><p>${esc(d.situation)}</p>${d.line&&d.line!=="……"?`<div class="line">"${esc(d.line)}"</div>`:""}${body}</article>`;
  const after=root.querySelector("#after");
  if(d.type==="choice"){
    root.querySelectorAll(".choice").forEach(b=>b.onclick=()=>{
      root.querySelectorAll(".choice").forEach(x=>{const c=d.choices.find(c=>c.key===x.dataset.k);x.classList.add(c.best?"right":"wrong");const w=x.querySelector(".why");w.textContent=(c.best?"✓ 最佳：":"")+c.why;w.classList.remove("hidden");});
      P.drills[id]={at:Date.now(),answer:b.dataset.k};save();after.classList.remove("hidden");});
  }else{
    root.querySelector("#reveal").onclick=()=>{P.drills[id]={at:Date.now(),answer:root.querySelector("#ans").value};save();after.classList.remove("hidden");after.scrollIntoView({behavior:"smooth"});};
  }
}
function review(){
  nav("review");
  const learning=C.phrases.filter(p=>P.phrases[p.id]==="learning");
  const pool=learning.length?learning:C.phrases;
  const p=pool[Math.floor(Math.random()*pool.length)];
  root.innerHTML=`<section class="page-head"><p>话术牌抽查</p><h1>这句话，什么时候拿出来最合适？</h1><span>${learning.length?`优先抽“还不会用”的 ${learning.length} 张牌。`:"从全部话术牌里随机抽一张。"}</span></section>
  <div class="box"><p class="src">这句话适合什么场合？怎么接进一句对话？先想，再翻答案。</p><div class="quote">${esc(p.text)}</div>
  <button class="btn" id="flip">翻答案</button><button class="btn ghost" id="again">换一句</button><div id="ansbox" class="hidden">${phraseCard(p)}</div></div>`;
  root.querySelector("#flip").onclick=()=>root.querySelector("#ansbox").classList.remove("hidden");
  root.querySelector("#again").onclick=review;bindPhrase();
}
function route(){
  const [page,id]=location.hash.slice(1).split("/");
  ({home,stories,phrases,drills,review}[page]||(page==="story"?()=>story(id):page==="drill"?()=>drill(id):home))();
}
window.addEventListener("hashchange",()=>{filter="all";route();window.scrollTo(0,0);root.focus({preventScroll:true});});
route();
})();
