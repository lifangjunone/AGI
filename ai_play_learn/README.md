# AI 调度员 · 玩中学 AI 和 agent

纯静态小游戏站，参考 `ai_english` / `ai_wencai` 的模式：内容和页面分开，构建脚本校验后生成索引。
灵感来自 HKUDS/Game-Anything（玩中学）和 Worker 755（扮演 AI 的子代理）。

## 玩法
你是总指挥 agent，过 5 关：
1. 上下文窗口：有限的记忆槽里放什么
2. 工具调用：查、算，还是直接答
3. 任务拆解：并行和依赖，排出最少轮次
4. 写任务说明：子代理只看得到你写的说明
5. 验证与谄媚：判断子代理的汇报能不能信

每关结束会讲“真实的 AI 是这样做的”。进度保存在 localStorage（`playlearn-progress-v1`）。

## 新增关卡
在 `content/levels/<序号>-<id>.json` 写一关，必填 id、order、title、type、concept、rounds、real。
type 取值：`slots`（容量 capacity + cards，必需卡片标 need）、`choice`（options 中恰好一个 best）、
`order`（tasks 带 deps，加 maxWaves、best）、`judge`（claims 的 answer 为 trust/check/reject）。
然后运行 `node scripts/build-catalog.mjs`。校验失败不覆盖旧索引，内容没变化不重写。

## 本地预览
直接打开 `index.html`（用离线索引 `catalog-data.js`），或者运行 `python3 -m http.server 8000`。

## 上线状态
已于 2026-12-17 上线：https://lifeyoume.icu/play-learn/ ，沿用 ai_english / ai_wencai 的阿里云静态版本发布方式。

当前 release：`20261217T070927949-656dda807082`，5 个关卡，公开访问，无需登录。
页面、脚本、样式和关卡索引的公网 SHA-256 校验通过；10 个既有产品入口回归均为 200。
部署路径、后续发布与回滚说明见 [服务记录](../deployments/services/ai-play-learn.md)。
