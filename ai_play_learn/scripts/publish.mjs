// 发布到 https://lifeyoume.icu/play-learn/ ，沿用 ai_english 的 release/current 原子切换方式。
// 用法：node scripts/publish.mjs [--bootstrap] [--force]
import { readdir, readFile, writeFile, mkdir, cp, rm } from "node:fs/promises";
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const stateDir = path.join(root, ".publish");
const lockDir = path.join(stateDir, "lock");
const publicFiles = ["index.html", "app.js", "style.css"];
const remoteBase = "/data/app/trend-forum/current/.play-learn";
const publicUrl = "https://lifeyoume.icu/play-learn/";
const run = (c, a) => execFileSync(c, a, { stdio: "pipe", timeout: 120000 }).toString().trim();
const hash = b => createHash("sha256").update(b).digest("hex");
await mkdir(stateDir, { recursive: true });
try { await mkdir(lockDir); } catch (e) {
  if (e.code === "EEXIST") throw new Error("另一个发布任务持有锁；确认没有发布进程后再删除 .publish/lock。");
  throw e;
}
let temp;
try {
  async function sourceDigest() {
    const items = [...publicFiles];
    for (const n of (await readdir(path.join(root, "content/levels"))).sort()) if (n.endsWith(".json")) items.push(`content/levels/${n}`);
    const d = [];
    for (const f of [...items, "scripts/build-catalog.mjs"]) d.push(`${f}:${hash(await readFile(path.join(root, f)))}`);
    return { items, version: hash(d.join("\n")) };
  }
  const before = await sourceDigest();
  let remoteVersion = "";
  try {
    remoteVersion = run("ssh", ["-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "aliyun",
      `if test -f ${remoteBase}/current/publication.json; then python3 -c 'import json; print(json.load(open("${remoteBase}/current/publication.json"))["version"])'; fi`]);
  } catch (e) { throw new Error(`SSH 检查失败，线上版本保持不变：${e.message}`); }
  if (remoteVersion === before.version && !process.argv.includes("--force")) {
    console.log(`内容没有变化；线上版本 ${remoteVersion.slice(0, 12)}。`);
  } else {
    temp = path.join(stateDir, `stage-${Date.now()}-${process.pid}`);
    await mkdir(path.join(temp, "content/levels"), { recursive: true });
    await mkdir(path.join(temp, "scripts"));
    for (const f of before.items) await cp(path.join(root, f), path.join(temp, f));
    await cp(path.join(root, "scripts/build-catalog.mjs"), path.join(temp, "scripts/build-catalog.mjs"));
    if ((await sourceDigest()).version !== before.version) throw new Error("复制期间内容有变化，请稍后重试。");
    execFileSync(process.execPath, [path.join(temp, "scripts/build-catalog.mjs")], { stdio: "inherit", timeout: 60000 });
    await rm(path.join(temp, "scripts"), { recursive: true });   // 不公开脚本
    await rm(path.join(temp, "content"), { recursive: true });   // 线上只需索引
    const manifest = {};
    for (const f of [...publicFiles, "catalog.json", "catalog-data.js"]) manifest[f] = hash(await readFile(path.join(temp, f)));
    const release = `${new Date().toISOString().replace(/[-:.]/g, "").replace("Z", "")}-${before.version.slice(0, 12)}`;
    await writeFile(path.join(temp, "publication.json"), JSON.stringify({ version: before.version, publishedAt: new Date().toISOString(), release, manifest }, null, 2));
    const archive = path.join(stateDir, `${release}.tar.gz`);
    run("tar", ["-czf", archive, "-C", temp, "."]);
    run("ssh", ["aliyun", `mkdir -p ${remoteBase}/incoming ${remoteBase}/releases`]);
    run("scp", [archive, `aliyun:${remoteBase}/incoming/${release}.tar.gz`]);
    run("scp", [path.join(root, "scripts/activate-release.py"), `aliyun:${remoteBase}/activate-release.py`]);
    console.log(run("ssh", ["aliyun", `python3 ${remoteBase}/activate-release.py ${release}`]));
    if (!process.argv.includes("--bootstrap")) {
      try {
        const online = run("curl", ["--fail", "--silent", "--show-error", "--max-time", "30", publicUrl + "publication.json"]);
        if (JSON.parse(online).version !== before.version) throw new Error("公网版本不一致");
      } catch (e) {
        run("ssh", ["aliyun", `python3 ${remoteBase}/activate-release.py ${release} --rollback`]);
        throw new Error(`公网校验失败，已回滚：${e.message}`);
      }
    }
    await writeFile(path.join(stateDir, "last-success.json"), JSON.stringify({ version: before.version, release, checkedAt: new Date().toISOString() }, null, 2));
    await rm(archive);
    console.log(`${process.argv.includes("--bootstrap") ? "已上传并激活，等待加路由" : "已发布"} ${publicUrl} (${release})`);
  }
} finally {
  if (temp) await rm(temp, { recursive: true, force: true });
  await rm(lockDir, { recursive: true });
}
