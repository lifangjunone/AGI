import { readdir, readFile, writeFile, rename, stat } from "node:fs/promises";
import { createHash } from "node:crypto";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const rootOption = process.argv.indexOf("--root");
const rootDir = rootOption >= 0
  ? path.resolve(process.argv[rootOption + 1])
  : path.resolve(path.dirname(__filename), "..");
const scenesDir = path.join(rootDir, "scenes");
const outFile = path.join(rootDir, "catalog.json");
const jsOutFile = path.join(rootDir, "catalog-data.js");
const categories = [
  { id: "food-shopping", name: "吃喝购物", pattern: /咖啡|餐厅|点餐|购物|付钱/ },
  { id: "transport", name: "交通出行", pattern: /机场|交通|火车|长途|租车|自驾/ },
  { id: "stay", name: "住宿", pattern: /酒店|住宿|入住|退房/ },
  { id: "explore", name: "游玩交流", pattern: /问路|景点|游玩|聊天|当地人/ },
  { id: "help-health", name: "求助与健康", pattern: /求助|紧急|药店|看病|健康|医院/ },
  { id: "other", name: "其他", pattern: null },
];

function stripTags(input = "") {
  return input.replace(/<[^>]+>/g, " ").replace(/&amp;/g, "&")
    .replace(/&quot;/g, '"').replace(/&#39;|&apos;/g, "'")
    .replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&nbsp;/g, " ")
    .replace(/\s+/g, " ").replace(/\s+([,.?])/g, "$1").trim();
}

function firstMatch(input, pattern) {
  const match = input.match(pattern);
  return match ? stripTags(match[1]) : "";
}

function allMatches(input, pattern) {
  return [...input.matchAll(pattern)].map((match) => stripTags(match[1])).filter(Boolean);
}

function readDesignMeta(input) {
  const design = input.match(/<!--\s*design([\s\S]*?)-->/i)?.[1] || "";
  const meta = {};
  for (const line of design.split("\n")) {
    const [key, ...rest] = line.split(":");
    if (!key || !rest.length) continue;
    meta[key.trim()] = rest.join(":").trim();
  }
  return meta;
}

function readTip(input) {
  const tipBlock = input.match(/<div[^>]+data-element-id="tip"[^>]*>([\s\S]*?)<\/div>\s*<\/div>\s*<\/body>/i)?.[1] || "";
  const tipTitle = firstMatch(tipBlock, /<div[^>]*font-size:15px[^>]*>([\s\S]*?)<\/div>/i);
  const tipBody = firstMatch(tipBlock, /<div[^>]*font-size:18px;line-height:1\.6;[^>]*>([\s\S]*?)<\/div>/i);
  return { tipTitle, tipBody };
}

function inferLevel(lines) {
  const text = lines.join(" ").toLowerCase();
  if (/\bwould\b|\bcould\b|\bpassport\b|\bstraight\b|\bpassword\b/.test(text)) return "A2";
  return "A1";
}

function estimateMinutes(lines) {
  return Math.max(4, Math.min(9, Math.round(lines.join(" ").split(/\s+/).length / 10)));
}

async function buildCatalog() {
  const entries = await readdir(scenesDir, { withFileTypes: true });
  const htmlFiles = entries
    .filter((entry) => entry.isFile() && entry.name.endsWith(".html"))
    .map((entry) => entry.name)
    .sort();

  const scenes = [];
  for (const fileName of htmlFiles) {
    const filePath = path.join(scenesDir, fileName);
    const html = await readFile(filePath, "utf8");
    const meta = readDesignMeta(html);
    const title = firstMatch(html, /<h1[^>]*>([\s\S]*?)<\/h1>/i).replace(/^[^\p{L}\p{N}]+/u, "");
    const badge = firstMatch(html, /<div[^>]*letter-spacing:[^>]*>([\s\S]*?)<\/div>/i);
    const englishLines = allMatches(html, /<p class="en">([\s\S]*?)<\/p>/gi);
    const chineseLines = allMatches(html, /<p class="zh">([\s\S]*?)<\/p>/gi);
    const notes = allMatches(html, /<p class="ipa">([\s\S]*?)<\/p>/gi);
    const { tipTitle, tipBody } = readTip(html);
    const image = firstMatch(html, /<img[^>]+src="([^"]+)"/i);
    const imageAlt = firstMatch(html, /<img[^>]+alt="([^"]+)"/i);
    const order = Number(badge.match(/第\s*(\d+)\s*张/)?.[1] || scenes.length + 1);

    // A half-written card must never replace the last working catalog.
    if (!title || !englishLines.length || englishLines.length !== chineseLines.length) {
      throw new Error(`${fileName}: 缺少标题/对话，或英文与中文句数不一致；未发布新索引。`);
    }
    if (image) {
      const resolved = path.resolve(scenesDir, image);
      if (!resolved.startsWith(`${scenesDir}${path.sep}`)) {
        throw new Error(`${fileName}: 配图路径必须在 scenes/ 内。`);
      }
      const imageStat = await stat(resolved);
      if (!imageStat.isFile() || !imageStat.size) {
        throw new Error(`${fileName}: 配图为空或不是文件；未发布新索引。`);
      }
    }

    scenes.push({
      id: path.basename(fileName, ".html"),
      order,
      title,
      category: categories.find(c => c.id === meta.category)?.id
        || categories.find(c => c.pattern?.test(title))?.id || "other",
      badge,
      level: inferLevel(englishLines),
      minutes: estimateMinutes(englishLines),
      accent: meta.palette?.match(/#[0-9A-Fa-f]{6}/g)?.[1] || "#2563EB",
      source: `scenes/${fileName}`,
      image: image ? `scenes/${image}` : "",
      imageAlt,
      finding: meta.finding || "",
      englishLines,
      chineseLines,
      notes,
      tipTitle,
      tipBody,
      keywords: [...title.matchAll(/[\p{Script=Han}A-Za-z]+/gu)].map((m) => m[0]),
    });
  }

  if (!scenes.length) throw new Error("没有有效场景，保留旧索引。");
  scenes.sort((a, b) => a.order - b.order || a.title.localeCompare(b.title));
  const version = createHash("sha256").update(JSON.stringify(scenes)).digest("hex");
  try {
    const previous = JSON.parse(await readFile(outFile, "utf8"));
    if (previous.version === version) {
      console.log(`No content changes: ${scenes.length} scenes.`);
      return;
    }
  } catch (error) {
    if (error.code !== "ENOENT" && !(error instanceof SyntaxError)) throw error;
  }
  const catalog = {
    generatedAt: new Date().toISOString(),
    version,
    sourceDirectory: "scenes",
    sceneCount: scenes.length,
    categories: categories.map(({ id, name }) => ({ id, name })),
    scenes,
  };

  const suffix = `.tmp-${process.pid}`;
  await writeFile(`${outFile}${suffix}`, `${JSON.stringify(catalog, null, 2)}\n`, "utf8");
  await writeFile(
    `${jsOutFile}${suffix}`,
    `window.AI_ENGLISH_CATALOG = ${JSON.stringify(catalog, null, 2)};\n`,
    "utf8",
  );
  await rename(`${jsOutFile}${suffix}`, jsOutFile);
  await rename(`${outFile}${suffix}`, outFile);
  console.log(`Built ${path.relative(rootDir, outFile)} and ${path.relative(rootDir, jsOutFile)} with ${scenes.length} scenes.`);
}

buildCatalog().catch((error) => {
  console.error(error);
  process.exit(1);
});
