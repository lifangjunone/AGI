# WorkBuddy 官方接入

官方依据（2026-12-17 核验）：https://open.workbuddy.cn/docs/openapi ，ACP 权限响应：https://agentclientprotocol.com/protocol/tool-calls 。

## 已批准范围

管理员共用 WorkBuddy 授权；首轮 DOC-03、XLS-02、MTG-02 各两次独立云端会话。接入 OAuth → 创建任务 → ACP initialize/load/prompt → 原生产物与日志入库 → 原有人工评分。API 日志不会自动提升为 E4，不生成虚构分数或零费用。

## 配置与授权

1. 在 https://open.workbuddy.cn 注册开发者并创建 Buddy 应用。
2. 配置 OAuth 回调：`https://lifeyoume.icu/assist-eval/api/integrations/workbuddy/callback`。
3. 授权列表添加 `user.task.invokable` 和 `user.task.readable`。
4. 平台管理员登录后打开 `https://lifeyoume.icu/assist-eval/workbuddy.html`，填写 Client ID / Client Secret，保存后授权。

凭据不经聊天、不写日志、不返回浏览器；使用 Fernet 加密存储于 SQLite，密钥在 StateDirectory 的 `workbuddy.key`（0600）。备份时必须同时保存数据库与该密钥，备份文件也按凭据保护。页面不保存输入密钥。更换应用或断开连接需先结束本地活动任务。回调由现有管理员认证保护，无需扩大公网匿名路径；授权前保持平台登录态。

可选环境变量：`WORKBUDDY_REDIRECT_URI`（本地测试回调）、`WORKBUDDY_WORKER=0`（隔离测试停用后台执行）、`WORKBUDDY_DOWNLOAD_HOSTS`（经核验的额外产物域名，以逗号分隔）。仅部署一个 Uvicorn worker。

## 执行边界

- 仅三个试跑任务。原始素材以 Base64 和 SHA256 嵌入指令，要求产品在沙箱还原；这是 API 文件传输适配试跑，应与手工上传评测分别解释。只发送 prompt、产物文件名和原始输入，不发送 rubric、acceptance、ground_truth 或 fixture_spec。
- 首轮任务串行执行；每条提交有幂等键。创建任务或 prompt 结果未知时不自动重发，避免重复计费。重启把活动任务标为 interrupted；可只读重新取回结果，不重复执行。
- 工具审批必须由管理员在页面逐次选择；不会自动授予工具权限。未识别的交互、连接断开、超时均保留日志并标为待处理，不能当作评测成功。
- 以 ACP prompt 响应的 stopReason 记录本轮结果。原生产物下载成功才标为 collected；完成本轮不代表质量合格。拒绝、取消、截断分别保留状态。
- 官方文档同时给出了 `/sessions/{id}` 网关地址与 `/acp` 沙箱地址。产物 REST 基址仅按已文档化的 `/acp` 推导；若实返网关地址且无可确认沙箱基址，标记 collection_pending，待真实响应核验，不拼造端点。
- 下载仅允许 WorkBuddy/agentos-run 官方域名及显式核验域名，禁用重定向；跨源文件不携带任务 token。大小、数量与时间有限额；原生文件入库前验证可打开。
- 只读任务查询遇到 401 时刷新 OAuth 凭据后重试一次；产物采集遇到 401 时重新查询任务取得沙箱凭据后重试一次。不会因此重新创建任务或重发 prompt。
- 费用未从官方账单核实前保持未知；无自动充值、核销或购买。当前官方接口页未给出任务单价。

## 实测状态

接入实现和合同测试不等于真实服务实测。真实授权、真实六次任务、真实产物与账单必须在开发者应用配置完成后单独记录。

2026-12-17 已发布到既有腾讯云服务。开发环境及生产 Python 3.14 隔离库均为 97 项测试通过（5 个弃用警告）。真实 Chromium 在 1440、390、320px 下验证无横向溢出；配置保存、密钥清空、未授权按钮禁用和授权跳转通过。审批显示/提交使用模拟任务验证，授权导航被拦截，未访问真实账户。生产状态 configured=false、connected=false，WorkBuddy 任务数为 0；未完成真实 API 端到端验收。运维备份与回退信息见工作区 `deployments/services/assist-eval.md`。
