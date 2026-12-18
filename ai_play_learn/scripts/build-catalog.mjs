// 校验 content/levels 并生成 catalog.json 与离线备用 catalog-data.js。用法：node scripts/build-catalog.mjs
import { readFile, writeFile, readdir } from "node:fs/promises";
import { createHash } from "node:crypto";
import path from "node:path";
import { fileURLToPath } from "node:url";
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const TYPES = ["slots","choice","order","judge"];
const fail = m => { console.error("校验失败，保留旧索引：" + m); process.exit(1); };
const dir = path.join(root, "content", "levels");
const levels = [];
for (const f of (await readdir(dir)).filter(f => f.endsWith(".json")).sort()) {
  let L; try { L = JSON.parse(await readFile(path.join(dir, f), "utf8")); } catch (e) { fail(`${f} 不是合法 JSON`); }
  for (const k of ["id","order","title","type","concept","rounds","real"]) if (L[k] == null || L[k] === "") fail(`${f} 缺少 ${k}`);
  if (!TYPES.includes(L.type)) fail(`${f} 类型无效 ${L.type}`);
  if (!Array.isArray(L.rounds) || !L.rounds.length) fail(`${f} 没有回合`);
  L.rounds.forEach((r, i) => {
    const at = `${f} 第${i + 1}回合`;
    if (L.type === "choice" && (r.options || []).filter(o => o.best).length !== 1) fail(`${at} 必须恰好一个最佳选项`);
    if (L.type === "slots") {
      const need = r.cards.filter(c => c.need).reduce((s, c) => s + c.cost, 0);
      if (!r.cards.some(c => c.need) || need > r.capacity) fail(`${at} 必需卡片放不下`);
    }
    if (L.type === "order") {
      const ids = new Set(r.tasks.map(t => t.id));
      for (const t of r.tasks) for (const d of t.deps || []) if (!ids.has(d)) fail(`${at} 依赖不存在 ${d}`);
      if (!(r.best <= r.maxWaves)) fail(`${at} best 超过 maxWaves`);
    }
    if (L.type === "judge" && r.claims.some(c => !["trust","check","reject"].includes(c.answer))) fail(`${at} 判断答案无效`);
  });
  levels.push(L);
}
const seen = new Set(); for (const L of levels) { if (seen.has(L.id)) fail(`id 重复 ${L.id}`); seen.add(L.id); }
levels.sort((a, b) => a.order - b.order);
const version = createHash("sha256").update(JSON.stringify(levels)).digest("hex").slice(0, 12);
const out = path.join(root, "catalog.json");
try { if (JSON.parse(await readFile(out, "utf8")).version === version) { console.log(`内容无变化（${version}），跳过。`); process.exit(0); } } catch {}
const text = JSON.stringify({ version, generatedAt: new Date().toISOString(), count: levels.length, levels }, null, 2);
await writeFile(out, text + "\n");
await writeFile(path.join(root, "catalog-data.js"), `window.PLAY_CATALOG = ${text};\n`);
console.log(`已生成 ${version}：关卡 ${levels.length}`);
