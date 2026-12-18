"use strict";
const $ = (s) => document.querySelector(s);
let catalog, category = "", page = 1;
const PAGE_SIZE = 40;
function node(tag, className, text) {
  const n = document.createElement(tag);
  if (className) n.className = className;
  if (text !== undefined) n.textContent = text;
  return n;
}
function size(bytes) {
  return bytes >= 1048576 ? (bytes / 1048576).toFixed(1) + " MB" : Math.max(1,Math.round(bytes / 1024)) + " KB";
}
function selectCategory(value) {
  category = value; page = 1; $("#category-select").value = value; render();
}
function render() {
  if (!catalog) return;
  const q = $("#search").value.trim().toLocaleLowerCase();
  const format = $("#format").value;
  const files = catalog.files.filter(f => (!category || f.category === category) && (!format || f.ext === format) && (!q || (f.name + " " + f.category + " " + f.path).toLocaleLowerCase().includes(q)));
  files.sort($("#sort").value === "size" ? (a,b) => b.size-a.size : (a,b) => a.name.localeCompare(b.name,"zh-CN",{numeric:true}));
  const pages = Math.max(1,Math.ceil(files.length/PAGE_SIZE)); page = Math.min(page,pages);
  $("#list-title").textContent = category || "全部资料";
  $("#result-count").textContent = "找到 " + files.length.toLocaleString() + " 份资料";
  $("#categories").querySelectorAll("button").forEach(b => b.setAttribute("aria-pressed",String(b.dataset.category === category)));
  const results = $("#results"); results.replaceChildren();
  if (!files.length) results.append(node("p","empty","没有找到匹配资料。试试更短的关键词，或清除筛选。"));
  files.slice((page-1)*PAGE_SIZE,page*PAGE_SIZE).forEach(f => {
    const row=node("article","resource");
    const badge=node("span","format-badge",f.ext.slice(1).toUpperCase());
    const detail=node("div","resource-detail"); detail.append(node("h3","",f.name));
    detail.append(node("p","resource-meta",f.category + " · " + size(f.size)));
    const a=node("a","download","下载 ↓"); a.href=f.url; a.download=f.name; a.setAttribute("aria-label","下载 " + f.name);
    row.append(badge,detail,a); results.append(row);
  });
  $("#prev").disabled=page===1; $("#next").disabled=page===pages;
  $("#page-number").textContent=page+" / "+pages;
}
async function init() {
  try {
    const response=await fetch("catalog.json",{cache:"no-cache"});
    if (!response.ok) throw new Error("目录请求失败："+response.status);
    catalog=await response.json();
    $("#file-count").textContent=catalog.files.length.toLocaleString();
    $("#category-count").textContent=catalog.categories.length;
    const options=[{name:"",count:catalog.files.length},...catalog.categories];
    options.forEach(c => {
      const b=node("button","category",c.name || "全部资料"); b.type="button"; b.dataset.category=c.name;
      b.append(node("span","category-count",c.count)); b.addEventListener("click",()=>selectCategory(c.name)); $("#categories").append(b);
      if (c.name) {const o=node("option","",c.name+"（"+c.count+"）");o.value=c.name;$("#category-select").append(o);}
    });
    [...new Set(catalog.files.map(f=>f.ext))].sort().forEach(ext=>{const o=node("option","",ext.slice(1).toUpperCase());o.value=ext;$("#format").append(o);});
    ["#search","#format","#sort"].forEach(s=>$(s).addEventListener(s==="#search"?"input":"change",()=>{page=1;render();}));
    $("#category-select").addEventListener("change",e=>selectCategory(e.target.value));
    $("#clear").addEventListener("click",()=>{$("#search").value="";$("#format").value="";selectCategory("");});
    $("#prev").addEventListener("click",()=>{page--;render();$(".list-heading").scrollIntoView({block:"start"});});
    $("#next").addEventListener("click",()=>{page++;render();$(".list-heading").scrollIntoView({block:"start"});});
    render();
  } catch(error) {
    $("#result-count").textContent="目录暂时无法加载";
    $("#results").append(node("p","empty","请刷新重试。若仍无法加载，请稍后再访问。"));
    console.error(error);
  }
}
init();
