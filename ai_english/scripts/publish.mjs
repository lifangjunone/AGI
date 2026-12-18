import { readdir, readFile, writeFile, mkdir, cp, rename, rm, stat } from "node:fs/promises";
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import path from "node:path";
import os from "node:os";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const stateDir = path.join(root, ".publish");
const lockDir = path.join(stateDir, "lock");
const publicFiles = ["index.html", "app.js", "lesson.js", "lesson.css", "analytics.js"];
const remoteBase = "/data/app/trend-forum/current/.ai-english";
const run = (command, args) => execFileSync(command, args, { stdio: "pipe", timeout: 120000 }).toString().trim();
const hash = buffer => createHash("sha256").update(buffer).digest("hex");
await mkdir(stateDir, { recursive: true });
try { await mkdir(lockDir); } catch (error) {
  if (error.code === "EEXIST") throw new Error("另一个发布任务持有锁；如异常中断，请核验无发布进程再移走 .publish/lock。");
  throw error;
}
let temp;
try {
  async function sourceDigest() {
    const items = [...publicFiles];
    for (const name of (await readdir(path.join(root, "scenes"))).sort()) {
      const info = await stat(path.join(root, "scenes", name));
      if (!info.isFile()) throw new Error(`不支持的嵌套资料目录：${name}`);
      if (!/\.(html|png|jpe?g|webp|svg)$/i.test(name)) throw new Error(`待归类资料：${name}；请先确认如何转成场景课。`);
      items.push(`scenes/${name}`);
    }
    const digest = [];
    for (const file of items) digest.push(`${file}:${hash(await readFile(path.join(root, file)))}`);
    for (const file of ["scripts/build-catalog.mjs", "scripts/build-audio.mjs"]) {
      digest.push(`${file}:${hash(await readFile(path.join(root,file)))}`);
    }
    return { items, version: hash(digest.join("\n")) };
  }
  const before = await sourceDigest();
  let remoteVersion = "";
  try {
    remoteVersion = run("ssh", ["-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "aliyun",
      `if test -f ${remoteBase}/current/publication.json; then python3 -c 'import json; print(json.load(open("${remoteBase}/current/publication.json"))["version"])'; fi`]);
  } catch (error) { throw new Error(`SSH 检查失败，保留线上版本：${error.message}`); }
  if (remoteVersion === before.version && !process.argv.includes("--force")) {
    console.log(`No changes; online version ${remoteVersion.slice(0, 12)}.`);
  } else {
    temp = path.join(stateDir, `stage-${Date.now()}-${process.pid}`);
    await mkdir(temp);
    await mkdir(path.join(temp, "scenes"));
    for (const file of before.items) await cp(path.join(root, file), path.join(temp, file));
    const after = await sourceDigest();
    if (after.version !== before.version) throw new Error("资料在复制期间发生变化，请下一轮重试。");
    run(process.execPath, [path.join(root, "scripts/build-catalog.mjs"), "--root", temp]);
    execFileSync(process.execPath, [path.join(root,"scripts/build-audio.mjs"),temp], {
      stdio:"inherit", timeout:600000,
    });
    const audioFiles = (await readdir(path.join(temp,"audio"))).map(name=>`audio/${name}`);
    const manifest = {};
    for (const file of [...before.items, ...audioFiles, "catalog.json", "catalog-data.js"]) {
      manifest[file] = hash(await readFile(path.join(temp, file)));
    }
    const release = `${new Date().toISOString().replace(/[-:.]/g, "").replace("Z", "")}-${before.version.slice(0, 12)}`;
    await writeFile(path.join(temp, "publication.json"), JSON.stringify({
      version: before.version, publishedAt: new Date().toISOString(), release, manifest,
    }, null, 2));
    const archive = path.join(stateDir, `${release}.tar.gz`);
    run("tar", ["-czf", archive, "-C", temp, "."]);
    run("ssh", ["aliyun", `mkdir -p ${remoteBase}/incoming ${remoteBase}/releases`]);
    run("scp", [archive, `aliyun:${remoteBase}/incoming/${release}.tar.gz`]);
    run("scp", [path.join(root, "scripts/activate-release.py"), `aliyun:${remoteBase}/activate-release.py`]);
    const result = run("ssh", ["aliyun", `python3 ${remoteBase}/activate-release.py ${release}`]);
    console.log(result);
    if (!process.argv.includes("--bootstrap")) {
      try {
        const online = run("curl", ["--fail", "--silent", "--show-error", "--max-time", "30",
          "https://lifeyoume.icu/ai-english/publication.json"]);
        if (JSON.parse(online).version !== before.version) throw new Error("公网版本不一致");
      } catch (error) {
        run("ssh", ["aliyun", `python3 ${remoteBase}/activate-release.py ${release} --rollback`]);
        throw new Error(`公网校验失败，已回滚：${error.message}`);
      }
    }
    await writeFile(path.join(stateDir, "last-success.json"), JSON.stringify({
      version: before.version, release, checkedAt: new Date().toISOString(),
    }, null, 2));
    // Remove only this task's explicitly named temporary archive.
    await rm(archive);
    console.log(`${process.argv.includes("--bootstrap") ? "Staged; route verification pending" : "Published"} https://lifeyoume.icu/ai-english/ (${release})`);
  }
} finally {
  if (temp) await rm(temp, { recursive: true });
  await rm(lockDir, { recursive: true });
}
