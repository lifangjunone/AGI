// Run only while the MaaS gateway is stopped, with its original env and data volume.
import { StateStore } from "/app/src/store.mjs";
import { readFile, writeFile, mkdir } from "node:fs/promises";
const file = "/var/lib/lifeyoume-maas/state.json";
const store = new StateStore(file, process.env.MAAS_MASTER_KEY);
await store.load();
await writeFile(`/var/lib/lifeyoume-maas/state.before-english-${Date.now()}.json`, await readFile(file), {mode:0o600});
const modelId = "lym-tts-english";
await store.mutate("english_tts.registered", "deployment", state => {
  if (!state.providers.some(x => x.id === "provider-tts-english")) state.providers.push({
    id:"provider-tts-english", name:"Tencent English CPU VITS", kind:"internal",
    baseUrl:"http://tts-english:43282/v1", secretEncrypted:"", enabled:true, createdAt:new Date().toISOString()
  });
  if (!state.deployments.some(x=>x.id==="deployment-tts-english")) state.deployments.push({
    id:"deployment-tts-english", name:"English VITS LJSpeech CPU", providerId:"provider-tts-english",
    upstreamModel:"sherpa-vits-ljs-2024-04-22", capabilities:["audio.speech"],
    enabled:true, health:"unknown", createdAt:new Date().toISOString()
  });
  if (!state.logicalModels.some(x=>x.id===modelId)) state.logicalModels.push({
    id:modelId,name:"英文语音（CPU 小模型）",capability:"audio.speech",
    routes:[{deploymentId:"deployment-tts-english",priority:1,weight:100}],
    enabled:true,statusNote:"English-only single speaker, voice-0, 22050 Hz",
    createdAt:new Date().toISOString()
  });
  if (!state.applications.some(x=>x.id==="ai-english")) state.applications.push({
    id:"ai-english",name:"场景英语学习站",enabled:true,allowedModels:[modelId],
    rpm:30,monthlyBudgetCny:20,createdAt:new Date().toISOString()
  });
});
await mkdir("/credentials", {recursive:true});
try { await readFile("/credentials/ai-english.key"); }
catch {
  const {token} = await store.createApplicationKey("ai-english", "Course audio generation", "deployment");
  await writeFile("/credentials/ai-english.key", token, {mode:0o600});
}
console.log("Registered English model and dedicated ai-english application; credentials not printed.");
