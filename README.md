# LifeYouMe Product Workspace

这是一个由多个本地优先 AI 产品、交付工具和学习产品组成的产品工作区。每个子项目都可以独立安装、运行、测试和发布；根目录只负责项目导航、协作关系和统一命名。

## 生产部署

生产环境采用“阿里云统一入口 + 腾讯云应用负载”的跨云架构。部署、迁移、故障
处理或重启任何线上服务前，先阅读：

- [部署总览与操作入口](deployments/README.md)
- [服务部署清单](deployments/SERVICE_INVENTORY.md)
- [服务器职责与连接方式](deployments/HOSTS.md)
- [迁移与回滚手册](deployments/runbooks/CROSS_CLOUD_MIGRATION.md)
- [共享 Nginx 安全规则](deployments/runbooks/SHARED_NGINX.md)

部署文档只记录非敏感拓扑、端口、路径、服务名和验证方法。密码、Token、API Key、
私钥及生产环境文件内容不得写入仓库或聊天。

Opportunity Factory 正从 GitHub 审计实验转向“政企 AI POC 验收与投标应答审计”Pay Skill；旧网站保留用于历史数据，不再作为主要商业方向。

微信虚拟支付已完成服务端签名、`short_series_goods` 道具直购、订单持久化和回调解析。
2026-09-11 已完成一笔 `¥1.00` 真实付款，微信回调到达生产服务，但因发货通知令牌
不匹配被拒绝，订单仍为 `PENDING`；在修正微信后台 Token 与服务器受限配置前，不宣称
微信收款闭环已完成。

当前生产状态：支付宝应用 `2021006197631772` 已上线，服务 `API_4BAB0CE91B3743BE` 已激活，卖家 ID 已配置，Pay Skill 在 `8788` 运行并由 `audit.lifeyoume.icu/api/pay-skills/` 暴露。已通过不付款的输入校验检查；真实付款和陌生用户收入仍待验证。

## 项目目录

### 2026-12 新增项目与资料

| 目录 | 内容 | 本地验证或运行 |
| --- | --- | --- |
| [ai_english/](ai_english/README.md) | 场景英语、双速音频与匿名学习统计 | `node ai_english/scripts/build-catalog.mjs` |
| [ai_wencai/](ai_wencai/README.md) | 古人接话局、诗词典故与练习 | `node ai_wencai/scripts/build-catalog.mjs` |
| [ai_play_learn/](ai_play_learn/README.md) | AI 调度员五关学习游戏 | `node ai_play_learn/scripts/build-catalog.mjs` |
| [assist-eval/](assist-eval/README.md) | 助理评测工作台与 WorkBuddy 授权接入 | 在项目虚拟环境运行 `pytest -q` |
| [mcp-sentinel/](mcp-sentinel/README.md) | MCP 配置审计、锁文件与只读报告 | 项目目录运行 `python3 -m unittest discover -s tests` |
| [quizlint/](quizlint/README.md) | 题库质检 CLI 与 HTML 报告 | 项目目录运行 `python3 -m unittest discover -s tests` |
| [cv-small-model-radar/](cv-small-model-radar/README.md) | 轻量视觉研究与个人高光候选 Demo | `node cv-small-model-radar/highlight-web/test_tracking.cjs` |

Word Atlas、TypeWords、英语词库保留独立上游克隆，不作为嵌套仓库提交；
上游版本与本地适配补丁见 [复现说明](deployments/upstreams/README.md)，
站点脚本与部署记录见 [服务清单](deployments/SERVICE_INVENTORY.md)。
历史文稿和截图移至 [archive/](archive/README.md)，交付材料保留在 `deliverables/`。
大型模型、WASM、源码 ZIP 和原始 PDF 保留本地；CV 恢复说明见其项目 README。

### 既有产品

| 目录 | 产品 | 定位 | 技术形态 |
| --- | --- | --- | --- |
| [`lifeyoume-platform/`](lifeyoume-platform/README.md) | LifeYouMe Platform | 已上线产品展厅、14 项公开目录、统一账号、跨子域 Web SSO、设备授权、运营控制和健康检查 | Python、SQLite、systemd、Nginx |
| [`technology-intelligence/`](technology-intelligence/README.md) | Technology Intelligence | 技术信号聚合、主题学习、需求匹配和 Demo 交接 | Python、Objective-C、WebKit |
| [`opportunity-factory/`](opportunity-factory/README.md) | Opportunity Factory | 将政企 AI 招标与 POC 材料转为可追踪的验收矩阵，通过 Pay Skill 按次自动收款与交付 | Python、SkillHub、支付宝 A2M、Objective-C |
| [`delivery-control-center/`](delivery-control-center/README.md) | Delivery Control Center | 从需求输入到研发、测试、部署和交付收据的桌面控制中心 | Electron、Node.js |
| [`delivery-pilot/`](delivery-pilot/README.md) | DeliveryPilot | Tauri 研发交付驾驶舱，负责执行、恢复、验收和质量门禁 | Tauri 2、React、Rust、Swift、SQLite |
| [`english-speaking-coach/`](english-speaking-coach/README.md) | English Speaking Coach | 面向成年人的英语口语训练和本地语音学习产品 | React、TypeScript、Capacitor、Python MLX |
| [`english-immersion-studio/`](english-immersion-studio/README.md) | English Immersion Studio | 通过成年 3D 数字员工、30 个本地纹理身份预设、离线照片烘焙、薄弱项推荐及语言分析构建沉浸式英语环境；生产级角色已选型 MetaHuman 5.7 | Electron、React、Three.js、MediaPipe、Neural TTS |
| [`avatar-generator-service/`](avatar-generator-service/README.md) | Local Avatar Generator | 在 Apple Silicon 上重绘可动画 GLB 材质，并保留骨骼、权重和面部 Morph Targets | Swift、MLX、Node.js |
| [`english-foundation/`](english-foundation/README.md) | English Foundation | 面向初学者的词汇、句子、语法和错项复习桌面产品 | Tauri 2、React、TypeScript、Rust |
| [`fde-playbook/`](fde-playbook/README.md) | FDE Playbook | FDE 岗位认知、交付方法、能力地图和制造业实战 | React、TypeScript、Vite |
| [`agent-workforce-console/`](agent-workforce-console/README.md) | Agent Workforce Console | 多 Agent 任务图、协作、评审和人工门禁控制台 | React、TypeScript、Vite |
| [`agent-workforce-lab/`](agent-workforce-lab/README.md) | Agent Workforce Lab | 本地数字员工校园，覆盖教学、考核、任务协作、成果验收和经验沉淀 | React、FastAPI、SQLite、Semantica |
| [`hover-translator/`](hover-translator/README.md) | Hover Translator | macOS 全局划词、悬停取词和英译中桌面工具 | Electron、React、Swift、Apple Vision |
| [`short-video-studio/`](short-video-studio/README.md) | FRAME/60 / 智助乖乖 | 生成 5–60 秒精确时长的 AI 短视频，并提供商品、公众号、朋友圈和开单页服务变现模块 | Node.js、FFmpeg、PWA、Electron、Taro、React |
| [`novel-video-studio/`](novel-video-studio/README.md) | 长卷制片厂 | 从 23 个已核验来源发现作品，按正文与章节动态规划全书分集，用户选定本季范围后再生产五分钟连续成片 | Node.js、Electron、PWA、火山方舟、FFmpeg |
| [`model-operations-studio/`](model-operations-studio/README.md) | Model Operations Studio | 本地优先的模型注册、部署、监控、配置与推理控制面 | Electron、React、Node.js、ComfyUI、llama.cpp |
| [`model-radar/`](model-radar/README.md) | LifeYouMe 模型雷达 | 每小时采集公开 AI 模型信号，按趋势动量、新鲜度和社区采用生成热度榜 | Node.js、原生 Web |
| [`mapproof/`](mapproof/README.md) | MapProof 图证 | 在发布前检查 Mermaid 与 AI 生成图的分支语义、复杂连线、关键路径和可读性，并导出验收报告 | Node.js、Mermaid、Docker |
| [`personal-privacy-vault/`](personal-privacy-vault/README.md) | 隐匣 | 使用统一账号进入、业务数据仍无服务端的个人隐私档案，支持本地搜索、自动锁定和加密备份 | React、TypeScript、Web Crypto、IndexedDB |
| [`daily-focus-widget/`](daily-focus-widget/README.md) | 今日小记 | 菜单栏常驻的轻量每日待办，支持全局呼出、快速隐藏、本地持久化和智能系统提醒 | Electron、原生 HTML/CSS/JS |
| [`kaidan-page/`](kaidan-page/README.md) | 开单页 Kaidan | 把个人技能商品化为三档报价、收入测算和可独立分享的服务售卖页 | React、TypeScript、Vite、Playwright |
| [`resume-forge/`](resume-forge/README.md) | ResumeForge / 简历锻造厂 | 将目标岗位 JD 与真实经历转为 ATS 可读、证据充分并可导出的一页简历 | React、TypeScript、Vite、Playwright |
| [`autonomous-income-engine/`](autonomous-income-engine/README.md) | Autonomous Income Engine | 商品图批量成品、公开获客入口、独立付款确认和数字交付收入实验 | Node.js、Canvas、Nginx、systemd |
| [`decision-model-lab/`](decision-model-lab/README.md) | Decision Model Lab | 校准决策模型评测、CLM 适配、概率校准和微调准入实验室 | Python、FastAPI、Docker、CLM |
| [`decision-studio/`](decision-studio/README.md) | 决策工作台 | 面向普通用户的结构化 AI 决策与 CLM/Jev 同题对比产品 | React、Vite、FastAPI、CLM |
| [`fde-daily-brief/`](fde-daily-brief/README.md) | FDE Daily Brief | 每天采集 FDE/AI 交付热点并生成可发布的结构化简报 | Node.js、Cron、火山方舟 |
| [`flowframe-studio/`](flowframe-studio/README.md) | FlowFrame Studio | AI 视频创作工作台，覆盖生成、素材、项目、时间线和模型配置 | React、Vite、Node.js |
| [`game-hub/`](game-hub/README.md) | 坐坐游戏厅 | 可持续扩展的网页小游戏大厅和首批五个轻量小游戏 | React、Vite、Playwright |
| [`homesort-ios/`](homesort-ios/README.md) | HomeSort | Android 默认 Launcher 与 iOS SwiftUI/WidgetKit 预测入口 | Kotlin、SwiftUI、WidgetKit、React 原型 |
| [`local-growth-cashflow/`](local-growth-cashflow/README.md) | 邻店增长 | 面向本地商家的低成本内容获客交付工作台 | Node.js、原生 Web |
| [`message-pet-mvp/`](message-pet-mvp/README.md) | 消息灵宠 MVP | 桌面宠物式多平台消息提醒、紧急待办和每日总结原型 | Electron、Node.js、原生 Web |
| [`meyou-agent-network/`](meyou-agent-network/README.md) | 遇见 MeYou | Agent 先替用户找人、破冰、接待和撮合，覆盖社群、心动、个人与企业四类关系入口 | React、Fastify、PostgreSQL、Redis |
| [`nexora-suite/`](nexora-suite/README.md) | Nexora Suite | 面向 AI 平台工程的 Core、Control、MaaS 与 Studio 四套件 | Go、Next.js、Kubernetes、Helm |
| [`lifeyoume-staffdeck/`](lifeyoume-staffdeck/README.md) | LifeYouMe StaffDeck | 企业数字员工平台本地化副本，覆盖知识检索、SOP 技能、执行闭环和桌面部署 | Python、FastAPI、React、Electron |
| [`novel-series-factory/`](novel-series-factory/README.md) | Novel Series Factory | 小说到完整多集视频的 AI 桌面制片系统商业 Beta | Electron、Node.js、Ark、Seedream、Seedance |
| [`skill-radar/`](skill-radar/README.md) | Skill Radar | 每日发现和展示增长最快的 AI Agent Skill 榜单 | Node.js、原生 Web、Nginx |
| [`travel-frame/`](travel-frame/README.md) | 旅帧 TravelFrame | 本地优先旅行照片整理、精选和隐私友好分析原型 | Vite、TensorFlow.js |
| [`trend-forum/`](trend-forum/README.md) | Trend Forum | 热点聚合、社区信息流和每日自动发文公网网站 | React、Vite、自动发布脚本 |
| [`video-intelligence-studio/`](video-intelligence-studio/README.md) | 叙镜 Narrative Lens | 视频理解、二创、裂变、知识图谱和任务中心工作台 | React、TypeScript、Express、Neo4j |
| [`duix-replica/`](duix-replica/README.md) | Duix Product Replica | Duix 营销站高保真复刻、官方开源 Avatar 客户端和文档源码归档 | React、Vite、Vue、Electron |

## 门户信息架构

`https://lifeyoume.icu/` 由 `lifeyoume-platform` 提供统一产品入口：

```text
lifeyoume.icu/
├── /                         LifeYouMe 产品展厅
├── /products                 多项公开产品与实验项目目录
├── /products/<product-id>    统一产品详情、状态和入口
├── /admin/                   账号与子产品登录策略管理后台
├── /resume/                  ResumeForge 求职简历工作台
├── /video/                   FRAME/60 / 智助乖乖
├── /vault/                   隐匣
├── /mapproof/                MapProof 图表发布验收台
└── 历史审计兼容路径          转交 Opportunity Factory

audit.lifeyoume.icu/           Opportunity Factory 审计产品
auth.lifeyoume.icu/            统一账号、Web SSO 与设备授权
ops.lifeyoume.icu/             受保护的平台运营控制面
billing.lifeyoume.icu/         统一计费服务边界
```

管理后台采用固定视口控制台，账号、产品登录策略和操作审计按独立视图切换，
长列表在工作区内搜索、分页和滚动，不再形成持续向下的长页面。管理员可启用
或禁用统一账号、为账号重置密码，并按产品动态开启或关闭登录要求。关闭后直接
进入子产品首页，开启后由统一身份服务完成登录；策略切换无需重新发布产品或
重载代理服务。

产品展厅和公开报告允许匿名浏览；进入产品工作台时统一跳转
`auth.lifeyoume.icu`。浏览器产品使用跨子域 HttpOnly 会话，Electron、Tauri、
PWA、小程序和原生客户端使用设备授权，不允许各产品再保存独立终端用户密码。
完整身份契约见 [`lifeyoume-platform/docs/SSO.md`](lifeyoume-platform/docs/SSO.md)。

## README 状态

下列既有产品和本月新增项目均以各自 `README.md` 为入口。每个 README 负责说明自身
定位、真实运行状态、构建测试方式、数据边界和统一身份接入方式；根 README 只
维护产品地图、门户架构和跨项目约束。

### 2026-09-11 最新交付状态

智助乖乖小程序已将“我的 → 公众号文章助手”从受个人主体限制的 `web-view`
入口替换为原生小程序页面 `pages/article/index`，直接调用
`https://www.lifeyoume.icu/video/api/assistant/generate`。本地 `npm run build:weapp`
已成功完成；体验版 `1.0.11` 已通过微信开发者工具上传，模拟器已进入原生页面并完成视觉验收。

### 小程序审核整改

智助乖乖小程序当前生产价格为：商品内容包 `¥1.00`，公众号文章和朋友圈社群各 `¥0.10`；配置接口、生成接口和结果展示已统一读取后台价格。小程序虚拟支付已开通，OfferID 为 `1450645427`，现网 ProductID 为 `zhizhu_content_pack`；现网 AppKey 已写入服务器受限环境，不进入仓库或聊天。

正式版生成请求曾因微信仅放行 `https://www.lifeyoume.icu`、客户端却请求裸域名而被本地拦截。修复版 `1.0.7` 已统一使用已放行的 `www` 域名并上传开发版本，等待重新提交审核和发布。

小程序数字内容包已接入微信虚拟支付道具直购代码：服务端下单签名、`requestVirtualPayment`、
发货通知幂等记录、订单状态查询和回调兼容解析均已实现。真实付款已发生，生产日志确认
`xpay_goods_deliver_notify` 到达，但 Token 校验失败；最新修复已部署，下一步需将微信后台
发货推送 Token 与服务器 `WECHAT_VIRTUAL_NOTIFY_TOKEN` 对齐后重新触发测试推送，并确认
订单变为 `DELIVERED`。详见 [`WECHAT-VIRTUAL-PAYMENT.md`](short-video-studio/docs/WECHAT-VIRTUAL-PAYMENT.md)。

## 产品协作链路

智助乖乖小程序已开始按“今日生活助手”布局：今日天气与出门提醒、心情、今日待办、照片写朋友圈、琐事拆解；完整商品内容包和视频生产继续由 Web/PWA/Electron 承载。

当前双端架构已开始落地：Web/PWA 新增 `/life/` 生活助手入口，小程序通过共享 `lifeAssistant` 服务读取今日快照、同步待办和心情；后端统一提供 `/api/life/*` 数据契约，后续可替换真实天气、照片视觉识别和身份同步实现。

开单页已按“产品入口合并、前端源码独立、部署服务共享”接入智助乖乖：`kaidan-page` 保持独立 React 源码和测试，构建产物由 `short-video-studio` 托管在 `/video/kaidan/`；用户可从 `/video/zhizhu/` 进入开单页，并将服务信息一键带回朋友圈与社群助手生成推广内容。

2026-09-11 功能验收记录见 [`short-video-studio/docs/QA-20260911-LIFE-AND-ZHIZHU.md`](short-video-studio/docs/QA-20260911-LIFE-AND-ZHIZHU.md)。

```text
Technology Intelligence
  ├─ 技术信号与需求匹配 ──> Opportunity Factory
  ├─ Demo handoff ──> Delivery Control Center
  └─ Demo handoff ──> DeliveryPilot

LifeYouMe Platform
  ├─ 产品注册、域名路由、运营状态和共享服务边界
  └─ 统一账号、Web SSO、设备授权和产品用户 ID

English Speaking Coach / English Immersion Studio / English Foundation / FDE Playbook / Agent Workforce Console
  └─ 独立运行的学习、培训和 Agent 协作产品

ResumeForge
  ├─ 本地岗位匹配、经历证据诊断和 ATS 友好简历导出
  └─ 与 FDE Playbook、English Speaking Coach、English Immersion Studio、English Foundation 组成求职成长产品线
```

## 快速开始

每个项目拥有独立依赖和验证命令。进入项目目录后，以该项目 README 为准。

```bash
cd technology-intelligence && ./scripts/build.sh
cd ../opportunity-factory && ./scripts/build.sh
cd ../delivery-control-center && npm install && npm start
cd ../delivery-pilot && npm install && npm run dev
cd ../english-speaking-coach && npm install && npm run dev
cd ../english-immersion-studio && npm install && npm run dev
cd ../avatar-generator-service && npm run download:weights && npm start
cd ../english-foundation && npm install && npm run tauri dev
cd ../fde-playbook && npm install && npm run dev
cd ../agent-workforce-console && npm install && npm run dev
cd ../agent-workforce-lab && python3 run.py
cd ../hover-translator && npm install && npm run dev
cd ../short-video-studio && npm install && npm run web
cd ../novel-video-studio && npm start
cd ../model-operations-studio && npm install && npm run dev
cd ../model-radar && npm start
cd ../mapproof && npm install && npm test && npm start
cd ../personal-privacy-vault && npm install && npm run dev
cd ../daily-focus-widget && npm install && npm start
cd ../kaidan-page && npm install && npm run dev
cd ../resume-forge && npm install && npm run dev
cd ../autonomous-income-engine && npm install && npm start
cd ../decision-model-lab && python3 -m venv .venv && . .venv/bin/activate && pip install -e '.[dev]' && decision-lab
cd ../decision-studio && npm install && npm run dev
cd ../fde-daily-brief && npm install && npm run run-now
cd ../flowframe-studio && npm install && npm run dev
cd ../game-hub && npm install && npm run dev
cd ../homesort-ios && npm install && npm run dev
cd ../local-growth-cashflow && npm start
cd ../message-pet-mvp && npm install && npm run desktop
cd ../meyou-agent-network && npm install && npm run dev
cd ../nexora-suite && make test
cd ../lifeyoume-staffdeck && ./scripts/dev_up.sh --detach
cd ../novel-series-factory && npm install && npm start
cd ../skill-radar && npm install && npm run serve
cd ../travel-frame && npm install && npm run dev
cd ../trend-forum && npm install && npm run dev
cd ../video-intelligence-studio && npm install && npm run dev
cd ../duix-replica/site && npm install && npm run dev
```

平台服务运行：

```bash
cd lifeyoume-platform
python3 -m unittest discover -s tests
SERVICE_ROLE=portal python3 platform/app.py
```

## 命名与兼容性

- 目录名统一采用小写 kebab-case，便于脚本、CI 和跨平台路径处理。
- 产品展示名与目录名保持一致，品牌内部标识可以暂时保留兼容别名。
- `EasySay`、`OneOPC`、`Nexora` 等旧产品标识可能仍出现在 App ID、本机数据目录、协议字段或历史交付物中，不应在没有迁移方案时直接修改。
- `technology-intelligence` 与 `opportunity-factory` 之间通过 macOS Application Support 文件和版本化 handoff 协作。

## 仓库约定

- 子项目独立维护 README、依赖声明、构建脚本和测试命令。
- 提交代码必须遵守 [`COMMIT_GUIDELINES.md`](COMMIT_GUIDELINES.md)，包括 README/CHANGELOG 同步、测试记录、禁止提交内容和推送后远端一致性校验。
- 不提交 `node_modules/`、`dist/`、`build/`、`target/`、本地模型、`.env`、私钥和证书。
- 生成的交付物、运行数据和测试证据必须与源码边界分离。
- 新增子项目时，必须同时补充本 README 和子项目 README。
- 功能开发完成后，必须在本 README 的“新增功能说明”中维护对应项目的真实能力说明。
- MetaHuman 源角色和组装资产不得提交到公开仓库；备份、重建和验收流程见 [`english-immersion-studio/docs/METAHUMAN_ASSET_REBUILD.md`](english-immersion-studio/docs/METAHUMAN_ASSET_REBUILD.md)。
- 版本级变更记录维护在 [`CHANGELOG.md`](CHANGELOG.md)，新增功能使用 `feat`，问题修复使用 `fix`，文档或工程说明使用 `docs`。

## GitHub 定时同步

macOS 每 3600 秒检查一次仓库。任务会提交工作区变更并推送到当前分支，不创建空提交；远端领先、疑似密钥或单文件超过 95 MB 时会安全停止或跳过风险文件。发现跳过项时会立即发送 macOS 系统通知，并将完整路径和原因写入 `~/Library/Logs/LifeYouMe/agi-github-sync-skipped.txt`。

`launchd` 可能被 macOS Desktop 目录 TCC 权限拦截，表现为 `Operation not permitted`。当前推荐使用由已授权终端会话启动的后台循环：

```bash
./scripts/start-auto-sync-loop.sh
./scripts/install-auto-sync.sh
./scripts/auto-sync-github.sh --dry-run
```

LaunchAgent 任务标识为 `com.lifeyoume.agi-github-sync`；后台循环 PID 位于 `~/Library/Application Support/LifeYouMe/agi-github-sync-loop.pid`。日志位于 `~/Library/Logs/LifeYouMe/`。自动提交只表示阶段性代码快照，不代表功能已经通过验收。

## 代码索引

仓库级代码地图位于 [`.planning/codebase/`](.planning/codebase/)，包含结构、架构、技术栈、集成、测试约定和风险记录。

## 新增功能说明

- `agent-workforce-lab`：新增本地数字员工校园系统，支持创建员工、导入经验、教学确认、场景考试、试岗授权、多成员任务、成果版本、真人验收和积分账本；另含零依赖 Work Shadow Recorder 原型。
- `model-radar`：新增 LifeYouMe 模型雷达，按小时采集 Hugging Face Trending 与 OpenRouter Models，提供热度榜、手动刷新、缓存兜底和 `/models/` 生产部署边界。
- `lifeyoume-staffdeck`：新增 StaffDeck 企业数字员工平台本地化副本，保留官方桌面、后端、前端、Harness 和打包资料，用于评估数字员工、SOP 技能、知识检索、MCP/API 执行和持续改进闭环。
- `duix-replica`：新增 Duix 产品复刻目录，包含高保真营销站实现、官方 Duix Avatar 开源客户端、官方文档和技能源码归档，并明确账号、计费、云生成和授权边界。
- `meyou-agent-network`：新增“遇见 MeYou”Agent 原生关系网络 Beta，支持持续找人、18+ 匿名双向心动匹配、个人公开页接待、社群成员撮合、企业客户收件箱、真人接管、授权审计和中英双语响应式体验。
- `flowframe-studio`：新增 AI 视频创作工作台，支持模型配置校验、生成任务、项目素材、图生视频、双轨时间线和 `/flowframe/` 生产部署边界。
- `nexora-suite`：新增 Nexora AI 平台套件，覆盖 Core、Control、MaaS 与 Studio 四个子系统，包含 Go API、Next.js 控制台、OpenAPI/事件契约、Docker Compose、Helm 与 Kubernetes 部署资料。
- `skill-radar`：新增 Skill Radar 榜单站点，支持采集公开 Skill 数据、分类排名、趋势展示、静态发布和定时刷新服务。
- `autonomous-income-engine`：新增商品图批量成品机和自动收入实验，支持本地浏览器图片处理、带预览标识效果、固定价格 checkout、独立付款确认、高清 ZIP 解锁、公开入口探活和自动化运营循环。
- `decision-model-lab`：新增校准决策模型实验室，适配 CLM Choice/Noul/Score/Rank 接口，提供准确率、ECE、Brier、NLL、延迟评测、可靠性图和 JSONL 评测契约。
- `decision-studio`：新增面向用户的结构化决策工作台，支持多候选选择、是/否、评分、排序、多问题和 CLM/Jev 同题对比；Jev Key 仅保存在浏览器会话。
- `fde-daily-brief`：新增 FDE/AI 交付日报生成器，支持公开信号采集、火山方舟生成、立即运行、定时任务和本地服务模式。
- `game-hub`：新增“坐坐游戏厅”网页游戏底座，首批提供节奏反应、闪记方格、盯住圆点、心算快跑和十秒直觉五个小游戏，并保留可扩展注册表。
- `homesort-ios`：新增 HomeSort 预测入口产品，Android 端可作为默认 Launcher，iOS 端提供 SwiftUI 主应用、WidgetKit 预测入口、本地预测记忆和订阅权益读取。
- `local-growth-cashflow`：新增本地商家内容服务工作台，围绕 99/399/1299 元三档验证报价，输出内容诊断、脚本、评价回复和交付清单。
- `message-pet-mvp`：新增桌面宠物式多平台消息中心，支持重要联系人/群聊、@我、紧急语义排序、待办提取、桌面悬浮和飞书事件接入边界。
- `novel-series-factory`：新增小说到完整多集视频的商业 Beta 制片系统，覆盖故事来源、动态分集、制片资产、逐集生产、质量门禁、商业交付包和真实模型配置门禁。
- `travel-frame`：新增本地优先旅行照片整理原型，围绕旅行精选、相似照片、待确认照片、质量解释和用户最终决定权设计移动优先体验。
- `trend-forum`：新增热点聚合与每日自动发文网站，复用 Technology Intelligence 日报数据，生成社区式信息流、平台榜单、数据源状态和 `/trends/` 部署入口。
- `video-intelligence-studio`：新增“叙镜 Narrative Lens”视频理解与二创工作台，提供本地视频上传、叙事摘要、Neo4j 人物/情节图谱、逐段转写、高光证据、二创策略和任务中心。
- `kaidan-page`：新增 ToC 变现产品“开单页”，支持从模板或空白服务开始，定义客户、结果承诺、动态交付项、联系方式和三档报价，补充真实案例、服务保障及 FAQ；提供移动编辑/预览、目标时薪成本价、营收与产能测算、价格梯度提示、发布缺项定位、买家分享链接和含真实联系 CTA 的独立 HTML 导出，当前未接入公网托管、支付和订单。
- `daily-focus-widget`：新增 macOS 每日待办桌面小工具“今日小记”，支持回车快速添加、完成进度、定时与置顶、菜单栏常驻、`Command + Shift + Space` 全局呼出、`Esc` 隐藏、左上/右上边缘单行折叠、五种便笺纸张颜色、开机启动及 11:00/15:00/19:00 节奏提醒；任务和外观设置仅写入本机 Application Support。
- `personal-privacy-vault`：新增本地优先个人隐私档案“隐匣”，主密码经 PBKDF2-SHA-256 310,000 次迭代派生 AES-256-GCM 密钥；标题、分类、字段与备注整体加密写入 IndexedDB，支持六类记录、私密字段遮蔽、常用标记、内存搜索、主密码轮换、5 分钟自动锁定及 `.pvault` 加密备份恢复，不连接业务服务器；已部署至 `https://lifeyoume.icu/vault/`。
- `novel-video-studio`：新增“推荐小说”目录，首批提供 16 部作品级公版核验的中英文热门经典，支持语言/关键词筛选、版权依据、原文来源和一键创建制片项目。
- `novel-video-studio`：重构推荐页为响应式影视选题书架，修复超宽屏信息稀疏、字号过小及第三方生成占位图直接暴露的问题。
- `novel-video-studio`：默认运行正式生产模式；缺少凭据或计费授权时进入明确门禁，不会用模拟结果冒充真实成片。
- `novel-video-studio`：升级为“小说项目 → 全书动态分集 → 用户选择本季连续范围 → 分集成片”生产体系；创建时不再预设集数，建议总集数由正文长度、章节边界和叙事密度决定。
- `novel-video-studio`：每集固定 5 分钟，由 10 个顺序执行的 30 秒 Seedance 片段组成；支持本季预算确认、逐集 FFmpeg 装配、尾帧连续生成和失败断点恢复。
- `novel-video-studio`：规划预览可升级为真实生成，成片完成后支持项目内播放和 MP4 下载；已跑通 5 秒 Seedance 2.5 真实生产链路。
- `english-immersion-studio`：新增沉浸式英语桌面训练产品，覆盖固定/推荐场景、CEFR 难度、语言分析、字幕模式、VRM/GLB 角色、MediaPipe 本地头像烘焙、Microsoft 神经语音和 MetaHuman 5.7 生产级数字人接入。
- `english-immersion-studio`：补充 [MetaHuman 资产重建说明](english-immersion-studio/docs/METAHUMAN_ASSET_REBUILD.md)，明确公共仓库边界、私有备份、角色重建和视觉验收要求。
- `avatar-generator-service`：新增 Apple Silicon 本地头像材质生成服务，基于 Hunyuan3D-Swift/MLX Paint 生成 GLB PBR 材质，并保留骨骼、权重和面部 Morph Targets。
- `metahuman-renderer`：新增 Unreal Engine 5.7 MetaHuman 渲染工程，用于承载 Pixel Streaming、角色状态桥接、摄像机、发型、服装和面部动画运行契约。
- `hover-translator`：新增 macOS 全局英语翻译工具，支持悬停取词、框选句子、双击单词、Apple Vision OCR、音标词性和离线词典回退。
- `opportunity-factory`：新增 ¥9.90 微信首单闭环，包含私有收款码、唯一付款备注、付款申报、后台核账确认、报告解锁和人民币收入记账；静态码不被伪装为自动支付接口。
- `opportunity-factory`：生产运行台同时兼容 `/admin` 与 `/admin/`，使用网页登录和安全会话 Cookie，避免原生 Basic Auth 在部分浏览器中显示空白或错误页。
- `opportunity-factory`：将商机罗盘左侧七阶段导航升级为动态扩散网络，并新增洞察、验证、成交、复利业务增长飞轮。
- `opportunity-factory`：将“历史报告”升级为应用内时间线，可直接回看最近 30 期商机及完整执行详情，不再跳转本地文件夹。
- `opportunity-factory`：网站新增与桌面端一致的“增长罗盘”favicon 和 Apple Touch 图标，替换浏览器默认地球图标。
- `opportunity-factory`：修复支付宝 discovery 并发调用 `alipay-cli` 导致本地凭据状态竞争、间歇返回 `Not logged in` 的问题；签约、服务和应用查询现按串行顺序执行。
- `opportunity-factory`：支付宝生产签约已提交，AI 按量付费服务 `API_4BAB0CE91B3743BE` 已为 `ACTIVE`，应用 `2021006197631772` 已为 `ON_LINE`；生产服务器已部署 Pay Skill 代码、代理路由及受限密钥文件，当前仅等待卖家 ID 注入后启动真实生产支付服务。
- `short-video-studio`：FRAME/60 扩展为同目录三端产品，包含可安装移动 PWA、Electron 桌面应用和 Web 工作台；三端共享模型代理、作品库及 FFmpeg 精确时长与画幅交付。
- `short-video-studio`：新增“商品短视频内容包”C 端验证入口，桌面 App、手机端 PWA、Web 共用生成与订单服务；支持免费标题预览、本地模板生成 10 个标题/3 条口播/3 套分镜/7 天计划；当前商品内容包定价 ¥1.00，已接入支付宝网页收款下单、回跳、异步通知、查询、退款、退款查询和关单代码，并部署到 `https://lifeyoume.icu/video/`。微信虚拟支付代码已完成但现网后端尚未部署，真实支付仍待配置和验证。
- `short-video-studio` 内容包页已修正滚动体验：撤销会截断表单的卡片内部滚动，改为完整页面滚动并压缩首屏标题与表单间距，确保输入和预览内容完整可访问。
- `short-video-studio` 页面继续支持滚轮和触摸滚动，同时隐藏原生滚动条视觉。
- `short-video-studio` 为样式资源增加版本参数，避免公网缓存导致旧滚动条样式残留。
- `short-video-studio` 重构桌面端内容包首屏为固定工作台，输入、预览和解锁操作无需页面滚动即可完成。
- `short-video-studio` 进一步压缩桌面端首屏垂直间距，补齐表单底部说明文字和卡片边界。
- `short-video-studio` 修复窄屏端首屏堆叠问题：生成前隐藏空预览区，让移动端直接完成输入和预览操作。
- `short-video-studio` 修复响应式 CSS 顺序问题，统一收口内容包布局覆盖规则。
- `short-video-studio` 内容包页完成 UI 重构，参考 Runway/CapCut/Canva 的任务工作区模式，强化步骤层级、空状态和主操作。
- `short-video-studio` 新增“智助乖乖”共享 Web 工作台 `/zhizhu/`，接入商品内容包、公众号文章助手、朋友圈与社群助手三类本地模板预览；Web 支付按钮已可创建支付宝订单，真实付款仍需单独验收。
- `short-video-studio` 新增 `apps/miniapp/` Taro 小程序，和 Web、Mobile、Desktop 入口并列，包含工作台、生成记录、我的三 Tab，并通过 HTTPS 复用共享生成接口；开发者工具配置已绑定真实 AppID `wxa087f03ad52dd2bf`，AppSecret 仅通过生产服务器受限环境注入。
- `short-video-studio` 新增 `/video/admin/` 后台管理，使用账号密码和 HttpOnly 会话保护，可动态修改三类内容工具价格，并查看支付宝订单状态；生产账号通过服务器受限环境文件注入。
- `short-video-studio` 支付回跳已补齐履约：支付宝异步通知或交易查询确认成功后，订单幂等标记为已履约，回跳页直接展示已购买的完整商品内容包。
- `short-video-studio` 移动端支付改为支付宝手机网站支付接口，优先唤起支付宝 App；支付结果页增加异步状态轮询和返回商品页面入口，后台仍提供退出登录。
- 真实移动端测试发现支付宝应用尚未授权 `alipay.trade.wap.pay`，已增加生产安全回退：默认使用已可用的网页支付接口，待支付宝开通权限后再通过 `ALIPAY_MOBILE_WAP_ENABLED=true` 启用 App 直达。
- 支付宝手机网站支付现已审核通过，生产服务已启用 `alipay.trade.wap.pay`；移动端新订单已验证使用 `QUICK_WAP_WAP_PAY`，并保留未授权或异常时的网页支付回退。
- `short-video-studio` 视频生成已改为可恢复的后台任务：用户支付/提交后不需要停留等待，页面显示任务进度，关闭后再次进入会继续查询任务状态。
- 当前生产视频接口仍要求配置视频模型服务；未配置时返回明确 `503`，不会创建假任务或误报生成成功。
- 生产环境已配置火山方舟 Seedance 2.5（`doubao-seedance-2-5-260628`），真实 5 秒 16:9 任务已完成并返回可访问 MP4。
- 已完成小程序订阅消息与公众号模板消息的服务端接入和任务完成触发；微信凭证、模板 ID 与用户授权仍需按平台要求配置，未配置时系统明确跳过通知。
- `short-video-studio` 已完成“智助乖乖”公众号和小程序入口打通：共享配置接口统一下发价格与渠道链接；个人主体小程序的公众号文章助手改为原生页面，公众号菜单仍可按工具参数直达共享工作台。
- `short-video-studio` 已完成小程序管理员扫码验证并更新 Taro `project.config.json` / `project.tt.json`；小程序订阅模板已配置，真实用户授权和完成消息发送仍需在真机小程序中验收。
- `short-video-studio` 新增公众号 Playwright 自动发布器，每天北京时间 08:30、17:30 各生成并发布一篇结构化文章；首次登录/二维码与平台风控确认仍需一次人工完成，失败会记录日志，不伪造发布成功。
- `short-video-studio` 公众号内容改为 Markdown 源文件 + 微信主题 HTML 渲染，首篇样稿加入 900×383 头图、段落留白、章节层级、重点引用和列表；发布闸门默认关闭，未通过预览验收不会发布。
- 公众号文章生成新增硬性规则：正文至少包含 3 张相关图片，用于分隔阅读节奏；少于 3 张时不允许进入发布流程。
- 首篇公众号内容补充产品目录与直接体验链接，并新增不同图片校验，重复使用同一张图时不允许发布。
- 首篇公众号封面升级为高质量三联场景视觉，适配公众号横版封面比例并已部署到生产静态目录。
- 首篇公众号封面 `001-normal-product-7-videos-hero.png` 已通过公众号官方素材接口上传到“智助乖乖”素材库，并验证微信返回图片地址为 HTTP 200；未保存或发布文章。
- 首篇公众号文章已通过官方草稿接口创建，回查确认标题、作者、正文和 `thumb_media_id` 均已绑定；当前仅保存为草稿，未发布。
- 本次发布验证已记录：公众号官方发布接口返回 `48001 api unauthorized`，后台网页发布入口同时提示“未授权使用切换账号能力”，因此当前仍保持草稿状态，未伪造发布成功。
- `short-video-studio` 小程序构建依赖已对齐 Taro 4.1.9 要求的 Webpack 5.91.0，准备导入微信开发者工具上传新版本。
- `short-video-studio` 小程序构建依赖进一步对齐 Taro 4.1.9 要求的 React Refresh 0.14.x，避免开发者工具构建时产生 peer 依赖冲突。
- `short-video-studio` 修复微信开发者工具不支持 SVG TabBar 图标的问题，改为兼容真机的文字 TabBar 配置。
- `short-video-studio` 已通过官方微信开发者工具上传小程序体验版 `1.0.4`；代码上传成功，尚未提交审核或正式发布。
- 已尝试在微信公众平台提交体验版 `1.0.4` 审核；平台因小程序主体尚未完成微信认证而拦截，当前仍处于体验版状态。
- 公众号后台已重新登录并确认 AppID `wx37ed8960d67b51f7`；模板消息入口当前提示无权限，网页授权域名配置尚未完成，AppSecret 仍需通过服务器受限环境注入。
- `novel-video-studio`：新增“长卷制片厂”自动生产控制台及 Web、可安装手机 PWA、Electron 桌面 App 三端入口；默认从项目工作台创建、筛选和打开小说项目，进入具体项目后再管理来源、六节点、资产与分集。小说检索支持 360 国内全网、9 个可配置站点和逐源审计；商业作品支持导入已授权 TXT/Markdown 全文、内容指纹与预览，任务规划使用 `glm-5-2-260617`，视频生成使用 Seedance 2.5。
- `model-operations-studio`：新增任务中心优先的跨平台本地 MaaS 控制面，支持自适应分页任务队列、ComfyUI WebSocket 实时阶段/采样进度、取消、失败重试和重启恢复；视频可选择 5/10/30/60 秒，长视频采用 5 秒分段续接与自动合并，产物直接在应用内播放。

## 远端仓库

```text
https://github.com/lifangjunone/AGI.git
```
