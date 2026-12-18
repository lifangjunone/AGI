// 校验 content/ 并生成 catalog.json 与离线备用 catalog-data.js。用法：node scripts/build-catalog.mjs
import { readFile, writeFile, readdir } from "node:fs/promises";
import { createHash } from "node:crypto";
import path from "node:path";
import { fileURLToPath } from "node:url";
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const CATEGORIES = [["comfort","安慰"],["encourage","劝勉"],["praise","赞美"],["selfmock","自嘲"],["rescue","救场"],["toast","祝酒"],["farewell","送别重逢"],["homesick","思乡"],["time","时间光阴"],["scenery","看风景"],["life","谈人生"],["refuse","得体拒绝"]].map(([id,name])=>({id,name}));
const REQUIRED = { stories:["id","title","credibility","source","paragraphs","skill"], phrases:["id","text","source","meaning","scene","category"], drills:["id","type","title","category","situation"] };
async function loadDir(name){
  const dir = path.join(root,"content",name);
  const items = [];
  for (const f of (await readdir(dir)).filter(f=>f.endsWith(".json")).sort()){
    const raw = JSON.parse(await readFile(path.join(dir,f),"utf8"));
    for (const it of Array.isArray(raw)?raw:[raw]){
      for (const k of REQUIRED[name]) if (it[k]==null||it[k]===""||(Array.isArray(it[k])&&!it[k].length)) throw new Error(`content/${name}/${f}：${it.id||"?"} 缺少 ${k}`);
      items.push(it);
    }
  }
  const seen=new Set(); for(const it of items){ if(seen.has(it.id)) throw new Error(`${name} id 重复：${it.id}`); seen.add(it.id); }
  return items.sort((a,b)=>(a.order??999)-(b.order??999)||a.id.localeCompare(b.id));
}
const stories=await loadDir("stories"), phrases=await loadDir("phrases"), drills=await loadDir("drills");
const cats=new Set(CATEGORIES.map(c=>c.id)), pids=new Set(phrases.map(p=>p.id)), dids=new Set(drills.map(d=>d.id));
for(const p of phrases) if(!cats.has(p.category)) throw new Error(`名句 ${p.id} 分类无效`);
for(const d of drills){
  if(!cats.has(d.category)) throw new Error(`练习 ${d.id} 分类无效`);
  if(!["open","choice"].includes(d.type)) throw new Error(`练习 ${d.id} 类型无效`);
  for(const h of d.hints||[]) if(!pids.has(h)) throw new Error(`练习 ${d.id} 引用不存在的名句 ${h}`);
  if(d.type==="open"&&!(d.demos||[]).length) throw new Error(`练习 ${d.id} 缺少示范`);
  if(d.type==="choice"&&(d.choices||[]).filter(c=>c.best).length!==1) throw new Error(`练习 ${d.id} 必须有且只有一个最佳选项`);
}
for(const s of stories){
  for(const p of s.phrases||[]) if(!pids.has(p)) throw new Error(`故事 ${s.id} 引用不存在的名句 ${p}`);
  if(s.drill&&!dids.has(s.drill)) throw new Error(`故事 ${s.id} 引用不存在的练习 ${s.drill}`);
}
const body={categories:CATEGORIES,stories,phrases,drills};
const version=createHash("sha256").update(JSON.stringify(body)).digest("hex").slice(0,12);
const out=path.join(root,"catalog.json");
try{ if(JSON.parse(await readFile(out,"utf8")).version===version){ console.log(`内容无变化（${version}），跳过。`); process.exit(0);} }catch{}
const text=JSON.stringify({version,generatedAt:new Date().toISOString(),counts:{stories:stories.length,phrases:phrases.length,drills:drills.length},...body},null,2);
await writeFile(out,text+"\n");
await writeFile(path.join(root,"catalog-data.js"),`window.WENCAI_CATALOG = ${text};\n`);
console.log(`已生成 ${version}：故事 ${stories.length}，名句 ${phrases.length}，练习 ${drills.length}`);
