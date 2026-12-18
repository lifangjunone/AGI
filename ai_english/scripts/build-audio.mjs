import { readFile, writeFile, mkdir, copyFile, stat, rename } from "node:fs/promises";
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const project = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const root = path.resolve(process.argv[2] || project);
const cache = path.join(project, ".publish", "audio-cache");
const revision = "sherpa-vits-ljs-2024-04-22";
const clean = text => text.replace(/[\p{Extended_Pictographic}\uFE0F\u200D]/gu, "").trim();
const hash = data => createHash("sha256").update(data).digest("hex");
const catalog = JSON.parse(await readFile(path.join(root, "catalog.json"), "utf8"));
await mkdir(cache, {recursive:true});
await mkdir(path.join(root, "audio"), {recursive:true});
const tasks = new Map();
for (const scene of catalog.scenes) {
  scene.audioLines = scene.englishLines.map(text => {
    const variants = {};
    for (const [mode, speed] of [["normal",1],["slow",.8]]) {
      const input = clean(text);
      const id = hash(JSON.stringify([revision, "voice-0", input, speed]));
      tasks.set(id, {id, text:input, speed});
      variants[mode] = `audio/${id}.wav`;
    }
    return variants;
  });
}
const missing = [];
for (const task of tasks.values()) {
  try {
    const info = await stat(path.join(cache, `${task.id}.wav`));
    if (info.size < 1000) throw Error("Invalid audio cache");
  } catch {missing.push(task);}
}
if (missing.length) {
  const result = execFileSync("ssh", ["-o","BatchMode=yes","-o","ConnectTimeout=10","tencent",
    "sudo python3 /data/app/lifeyoume-tts/maas-audio-batch.py"], {
    input:JSON.stringify(missing), encoding:"utf8", timeout:600000, maxBuffer:64*1024*1024,
  });
  for (const line of result.trim().split("\n")) {
    const item = JSON.parse(line);
    if (!tasks.has(item.id) || item.model !== revision) throw Error("Unexpected MaaS model or task");
    const audio = Buffer.from(item.audio,"base64");
    if (audio.toString("ascii",0,4)!=="RIFF" || audio.toString("ascii",8,12)!=="WAVE")
      throw Error("Invalid WAV");
    const file = path.join(cache, `${item.id}.wav`);
    await writeFile(`${file}.tmp`, audio);
    await rename(`${file}.tmp`, file);
  }
}
for (const task of tasks.values()) {
  await copyFile(path.join(cache,`${task.id}.wav`),path.join(root,"audio",`${task.id}.wav`));
}
catalog.speech = {model:"lym-tts-english", revision, voice:"voice-0", language:"en-US"};
catalog.version = hash(JSON.stringify([catalog.scenes,catalog.speech]));
await writeFile(path.join(root,"catalog.json"),JSON.stringify(catalog,null,2));
await writeFile(path.join(root,"catalog-data.js"),`window.AI_ENGLISH_CATALOG = ${JSON.stringify(catalog)};\n`);
console.log(`MaaS English audio: ${missing.length} generated, ${tasks.size-missing.length} reused.`);
