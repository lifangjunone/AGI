# Changelog

## 2026-12-18

### feat

- Added CV Small Model Radar research, camera tracking, browser-local highlight candidates and the associated deployment assets; model weights and oversized WASM remain external with recorded checksums.
- Added scenario English with dual-speed audio, poetry conversation practice and the five-level AI dispatcher learning game.
- Added Assist Eval with WorkBuddy OAuth/task/artifact integration, MCP Sentinel configuration auditing, and QuizLint quiz-bank checks and reports.
- Connected anonymous English usage statistics to the platform and added an isolated English CPU TTS runtime to MaaS.
- Recorded Word Atlas, TypeWords and English resource vault deployments, preserving upstream revisions and local source adaptations as reproducible patches.

### docs

- Updated root and product navigation, service inventory and deployment records; retained social promotion deliverables and source-package verification metadata.

### test

- Passed 109 MCP Sentinel, 188 QuizLint, 97 Assist Eval, 57 MaaS and 3 CV tracking tests, plus browser tracking checks and three learning catalog builds.
- Platform tests passed 36 of 37: the remaining test assumes 25 registered products, while the previous commit already contained 36 and this snapshot contains 37. Full-suite success is not claimed.
- Checked syntax of 115 Python and 36 JavaScript files and confirmed 13 public entry points returned HTTP 200. Detailed scope and exclusions are in `deployments/records/commit-2026-12-18.md`.

### chore

- Archived historical drafts, diagrams and product screenshots under `archive/workspace-history-2026-12-17/`, retaining path and SHA-256 manifests.
- Excluded local recovery backups, independent upstream clones, runtime files, large model/WASM assets and delivery ZIPs; the files remain local.
- Removed the empty root package lock; usable project lockfiles remain with their projects.

## 2026-11-02

### feat

- Added `mapproof`, a LifeYouMe subproject for publish-time Mermaid and AI-diagram QA, including branch-label, cycle, hub-density, isolated-node and cognitive-load checks, critical-path extraction, local rendering, and Markdown acceptance reports.
- Deployed MapProof to Tencent Cloud as a read-only non-root container on `127.0.0.1:45210`, with an Aliyun reverse SSH tunnel and append-only `/mapproof/` shared Nginx route.
- Reworked `agent-workforce-lab` around an open-source-first MyContext foundation, with separate employee and operations flows, evidence-backed learning, trial work, collaboration, review, and recovery coverage.
- Expanded `meyou-agent-network` with organization reception, customer-agent authority, memory, knowledge answers, message delivery, worker health, public company pages, and matching API/web tests.
- Added production-grade authentication, callback routing, agent creation, gallery sessions, tool-test handling, packaging checks, and deployment evidence to `lifeyoume-staffdeck`.
- Added shared production topology documentation and runbooks for the Aliyun edge and Tencent application hosts without storing credentials.
- Enhanced Trend Forum with Horizon scoring, cross-source deduplication, deep insights, stable detail URLs, scheduled refresh, and stale-data fallback.
- Improved the LifeYouMe portal account flow, Duix local workspace, and Autonomous Income Engine administration and recovery paths.
- Added the `antix-avatar-studio` and `lifeyoume-maas` workspaces with their own project documentation and verification assets.

### verify

- Passed 4 analyzer tests, JavaScript syntax checks, desktop/mobile local and production browser checks, zero-console-error validation, and issue-example scoring.
- Preserved the shared Nginx inode, passed candidate and live `nginx -t`, reloaded without recreating the proxy container, and confirmed MapProof plus eight representative existing products returned HTTP 200.

### fix

- Fixed MapProof scoring so diagrams with unresolved feedback loops no longer receive 100 / “可发布”; feedback loops are now shown separately from the main critical path, the default example scores 84 / “需复核”, and the risky example scores 48 / “暂缓发布”.
- Improved MapProof desktop readability by widening the diagram column and preserving Mermaid source semantics with horizontal scrolling instead of hard-wrapping arrows and labels.
- Reworked MapProof UI/UX into an “open and work” diagram review bench: compact task brief, source/canvas/quality-sheet navigation, tighter first-screen density, stronger canvas focus, right-side QA sheet hierarchy, mobile 44px touch targets, and three-viewport production validation.

## 2026-10-28

### feat

- Added `agent-workforce-lab`, a local digital-employee campus for teaching, exams, trial work, multi-member tasks, versioned deliverables, human acceptance, and work-shadow capture.
- Added `model-radar`, a LifeYouMe model-ranking product that refreshes public AI model signals hourly from Hugging Face Trending and OpenRouter Models, with cache fallback and `/models/` deployment support.
- Added `lifeyoume-staffdeck`, a localized StaffDeck workspace snapshot for evaluating enterprise digital employees, SOP skills, document-structure-aware retrieval, desktop packaging, and execution loops.
- Added `duix-replica`, a Duix product replica workspace with a high-fidelity marketing site, official avatar client source, documentation source, skills source, and explicit licensing/product-boundary notes.
- Expanded `duix-replica` with local in-app avatar creation, saved-avatar library, project inquiry, documentation, licensing panels, focus trapping, and refreshed desktop/mobile evidence screenshots.
- Expanded LifeYouMe Platform, MeYou Agent Network, Nexora Suite, Autonomous Income Engine, Short Video Studio, Technology Intelligence, and Trend Forum with product registration, admin, automation, runtime, and deployment updates.

### docs

- Updated the root README project catalog, quick-start commands, feature notes, and top-level README count for the new product directories.

## 2026-10-22

### feat

- Added `flowframe-studio`, an AI video creation workspace with provider model verification, generation jobs, owned uploads, image-to-video handling, project persistence, timeline state, deployment assets, and `/flowframe/` Nginx route packaging.
- Added `nexora-suite` as a normal top-level product directory under the shared AGI repository, with Core, Control, MaaS, and Studio services, Go APIs, Next.js consoles, OpenAPI/event contracts, Docker Compose, Helm, Kubernetes docs, and edition smoke scripts.
- Added `skill-radar`, a public AI Agent Skill ranking site with collector tests, static UI, daily data history, visual review evidence, Nginx route installation, static push script, and systemd timer/service units.
- Expanded `autonomous-income-engine` with a consumer evidence pack product, mobile admin PWA, social publishing scheduler, product matrix ranking, promotion evidence, WeChat payment/contact assets, runtime verification, and safer shared Nginx deployment behavior.
- Expanded `novel-series-factory` into a deployable Story Studio product with server APIs, production deploy scripts, service units, desktop icon build assets, richer pipeline continuity, quality gates, and end-to-end production tests.
- Expanded `lifeyoume-platform` with product access/login policy controls, persistent auth store capabilities, favicon assets, MeYou certificate renewal helper, and catalog entries for Story Studio, MeYou, FlowFrame, and Skill Radar.
- Added MeYou Agent Network as a LifeYouMe product with Agent identity, privacy tiers, continuous matching, anonymous mutual-like mode, personal and business reception, community matching, usage plans, PostgreSQL/Redis/BullMQ infrastructure, and bilingual responsive UI.

### docs

- Added workspace `AGENTS.md` shared Nginx safety rules and a root `.gitignore` update to keep TypeScript build info and local Go binaries out of the single top-level repository.
- Added root `COMMIT_GUIDELINES.md` to define commit requirements, README and changelog synchronization, commit message types, forbidden files, testing expectations, shared Nginx safety, push verification, and post-commit reporting.
- Linked the commit guidelines from the root README repository conventions.

## 2026-10-13

### feat

- Added `autonomous-income-engine`, a self-contained product-image batch studio and autonomous income experiment with local browser image processing, checkout creation, payment confirmation, ZIP delivery, monitoring, and operational automation.
- Added `decision-model-lab` and `decision-studio` for CLM/Jev decision exploration, calibrated evaluation, structured choice/score/rank tasks, and user-facing decision workflows.
- Added `fde-daily-brief`, `trend-forum`, and `local-growth-cashflow` to cover FDE briefing, trend publishing, and local merchant content-service cashflow experiments.
- Added `game-hub`, `homesort-ios`, `message-pet-mvp`, `travel-frame`, and `video-intelligence-studio` as new product prototypes for lightweight games, predictive app launch, message triage, travel photo organization, and video intelligence.
- Added `novel-series-factory`, a commercial-beta desktop production system for turning novels and original stories into multi-episode AI video series.
- Expanded LifeYouMe platform registration and proxy/product configuration to include the newly added products and routes.

### fix

- Updated LifeYouMe platform authentication, product config, Nginx platform config, and regression tests for the expanded product workspace.
- Updated Opportunity Factory proxy compose configuration for the current deployment layout.

### docs

- Updated the root README project catalog, quick-start commands, feature notes, and per-project documentation coverage.
- Added `fde-daily-brief/README.md` so every top-level product directory in this commit has its own project README.

## 2026-09-15

### feat

- 新增独立 ToC 项目 `resume-forge`（ResumeForge / 简历锻造厂）：用户可编辑个人资料、技能、教育和多段工作经历，粘贴目标岗位 JD 后查看可解释的 ATS 关键词覆盖、资料完整度和匹配得分。
- 新增事实句锻造器和逐条成果诊断：按动作、数字证据、业务影响与长度检查要点，只组合用户提供的真实信息，不补造经历或业绩。
- 新增单栏 A4 实时预览、本地草稿、手机编辑/预览/诊断模式，以及文本可选择的独立 HTML 导出；首版不依赖账号、模型 API 或后端。
- 将 ResumeForge 作为独立产品接入 LifeYouMe：新增 `/resume/` 静态路由、`resume-forge` 产品注册、可选统一账号状态和独立部署脚本，不进入智助乖乖业务模块。
- 门户新增 `collection` 与 `related_ids` 产品关联能力，ResumeForge、FDE Playbook 和三款英语产品组成“求职成长产品线”；FDE 入行页面新增直达岗位简历的行动入口。
- 统一生产 Nginx 配置来源：代理容器改为挂载 `lifeyoume-platform/deploy/nginx-platform.conf`，ResumeForge 静态产物以只读卷独立挂载。计费服务仍为 `checkout_enabled=false`，未展示不可用购买入口。
- 将 `kaidan-page` 按独立前端模块接入 `short-video-studio`：新增 `npm run kaidan:build`，构建结果同步到 `public/kaidan/`，共享服务新增 `/kaidan/` 入口和 `/api/assistant/config.channels.kaidan`。
- 智助乖乖 `/zhizhu/` 新增第四个“开单页”模块入口；开单页新增“生成推广内容”，将服务名称、结果承诺、主推价格和 CTA 带入朋友圈与社群助手。
- 保持交易边界：本轮不复用平台自营数字内容支付代收个人服务订单，开单页继续使用本地草稿和 URL 买家预览。

### verify

- `resume-forge` 通过 9 项领域测试、2 项 Playwright 桌面/手机核心旅程、TypeScript/Vite 生产构建与零漏洞依赖审计；1120×720 和 390×844 均无横向溢出。
- LifeYouMe 接入后，ResumeForge 通过 9 项领域测试和 3 项 Playwright 旅程；平台通过 16 项测试，FDE Playbook 通过 TypeScript/Vite 构建和 1120×720 浏览器入口检查。
- 生产环境已上线 `https://lifeyoume.icu/resume/` 与产品详情页；浏览器验证统一账号入口、FDE 来源跳转、4 个关联产品、控制台和响应式布局通过，隐匣、智助乖乖与审计旧路由回归均为 HTTP 200。
- `short-video-studio` 通过 19 项测试，新增 Playwright 集成测试覆盖“智助乖乖 → 开单页 → 推广内容预填”；`kaidan-page` 通过 12 项领域测试、3 项浏览器测试和零漏洞依赖审计。
- 在 1120×720 验证智助乖乖第四模块卡片和共享服务内开单页，页面无横向溢出或内容遮挡。

## 2026-09-14

### feat

- 新增独立 ToC 项目 `kaidan-page`（开单页）：把个人技能包装为客户定位、结果承诺、交付清单和三档报价，提供发布准备度、移动端实时售卖页、营收/平台费/产能测算、Pro 盈亏平衡提示、浏览器本地草稿、首发文案复制及独立 HTML 导出。
- 明确首版商业模型为免费发布 1 个服务并在未来真实成交后收取 3% 平台费，Pro 版目标价格为 `¥29/月`；当前版本未接入公网发布、支付和订单，不将预测收入表述为真实收入。
- 将 `kaidan-page` 升级为产品级工作流：新增微信/邮箱/电话与 CTA 配置、三档方案买家预览、价格梯度提示、交付周期展示、发布缺项定位、最近保存时间、旧草稿迁移、剪贴板失败反馈和清空确认。
- 重构手机 UX 为“编辑 / 预览”分段模式，默认直接编辑并移除遮挡表单的固定行动条；桌面继续保留实时并排预览与阶段行动条。
- 丰富 `kaidan-page` 成交能力：交付项可动态增删，新增真实案例、服务保障、FAQ、成交说服力评分，以及按目标时薪和每单工时计算的成本底价与建议主推价。
- 新增无后端买家预览链接：完整服务信息编码在 URL 中，买家可查看完整成交页、切换三档套餐、阅读 FAQ 并复制卖家联系方式；独立 HTML 导出同步包含案例、保障和 FAQ。

### verify

- `kaidan-page` 通过 9 项领域单元测试、2 项 Playwright 桌面/手机核心旅程、TypeScript/Vite 生产构建、零漏洞依赖审计和 `git diff --check`。
- 在 1120×720 与 390×844 视口验证模板切换、三档定价与预览、收入测算、HTML 下载、重置保护、移动编辑/预览切换、导航、草稿刷新恢复和无横向溢出；六维 UI 复审由 18/24 提升至 23/24。
- 丰富功能后通过 12 项领域测试和 3 项 Playwright 创建者/手机/买家旅程；买家成交页完成 390×844 全页截图验收，运行时无控制台错误。

## 2026-09-11

### fix

- 将个人主体小程序的“公众号文章助手”从无法使用的 `web-view` 改为原生
  `pages/article/index` 页面，直接调用生产文章预览接口；修复新页面样式中
  不存在的 `$color-accent-dark` 变量，`npm run build:weapp` 已验证通过。
- 修复微信虚拟支付发货通知解析：清理 XML 字段空白，并兼容官方 JSON 事件及
  `MiniGame.Payload` 嵌套订单字段；修复已部署到 Aliyun。
- 已上传小程序体验版 `1.0.11`；模拟器已验证“我的 → 公众号文章助手”进入原生页面，
 生产文章预览接口返回 HTTP 201 和动态价格 `¥0.10`，完整内容包支付仍按当前小程序首版边界暂未开放。

### feat

- `short-video-studio/apps/miniapp` 首页从单一内容工作台升级为“今日生活助手”入口，新增天气/出门提醒、心情、待办摘要和快捷操作。
- 新增照片写朋友圈页面与本地优先图片选择、风格化文案模板、图片选择顺序提示和复制能力；新增今日待办/琐事拆解页面，支持本地保存和步骤生成。
- 新增产品设计文档 [`short-video-studio/docs/PRODUCT-DESIGN-ZHIZHU-GUAGUA.md`](short-video-studio/docs/PRODUCT-DESIGN-ZHIZHU-GUAGUA.md)，包含 Mermaid 产品架构图、端侧分工、审核边界和验证指标。
- 新增共享生活助手服务 `lib/life-assistant.mjs`、`/api/life/*` 数据契约和 Web/PWA `/life/` 入口；小程序 `lifeAssistant` 服务开始接入今日快照、待办和心情同步。
- Aliyun 生产服务已部署并验证 `/video/life/`、`/video/api/life/today`、`/video/api/status` 均返回 HTTP 200；小程序重新构建并上传体验版 `1.0.9`，上传结果为成功。
- 完成功能验收：Web 三类内容工具均生成成功；修复 `zhizhu.css` 和图标在 `/video/zhizhu/` 下的生产路径 404；记录小程序“我的”页面中 WebView 业务域名未配置、完成通知缺少 `jobId`、Web 支付按钮仍禁用三个剩余问题。详见 [`docs/QA-20260911-LIFE-AND-ZHIZHU.md`](short-video-studio/docs/QA-20260911-LIFE-AND-ZHIZHU.md)。
- 新增 `daily-focus-widget` macOS 桌面小工具“今日小记”：提供回车快速添加、完成/编辑/删除、定时与置顶、今日进度、菜单栏常驻、全局快捷键呼出、快速隐藏、窗口置顶和开机启动；智能提醒在隐藏窗口后仍由主进程按到期时间及 11:00/15:00/19:00 节奏运行，任务只保存在本机。
- `daily-focus-widget` 新增屏幕边缘便签条：窗口可在完整 `420×620` 待办视图与 `286×46` 单行状态条间切换，状态条按设置固定到当前显示器左上角或右上角，并保留日期和未完成数量；同时新增青绿、暖黄、雾粉、浅蓝、白色五种带纸张纹理的持久化配色。
- `short-video-studio` 新增微信消息推送服务器 `GET` Token 校验，回调地址已通过微信后台验证；OfferID `1450645427`、ProductID `zhizhu_content_pack`、推送 Token 和现网 AppKey 已分别配置到服务器受限环境，不进入仓库或聊天。
- 已通过微信公众平台后台创建并发布“商品内容包”虚拟支付道具，价格为 `¥1.00`；生产服务已部署并确认 `enabled=true`，待真机完成真实小额支付和发货回调验收。
- 小程序最新支付代码已通过微信开发者工具上传体验版 `1.0.8`，当前可用开发者工具二维码进行真机体验。

### verify

- 已通过微信开发者工具完成一笔 `¥1.00` 真实虚拟支付；微信支付确认页出现且生产服务收到
  发货通知请求。当前订单因服务器 Token 与微信后台发货推送 Token 不匹配仍为 `PENDING`，
  因此微信自动发货闭环尚未完成。

### verify

- `daily-focus-widget` 通过 7 项提醒、设置持久化与窗口定位测试，以及 Electron 真实交互和展开/折叠视觉检查；左右上角停靠、单行展开、纸张换色及完整待办链路可用，页面无溢出或控制台错误，并成功生成未签名 macOS arm64 应用。

## 2026-09-10

### fix

- 修正微信虚拟支付发货回调解析：兼容官方 `WeChatPayInfo.MchOrderNo` 嵌套字段；支付参数增加必需的 `short_series_goods` 模式，并增加订单签名与回调回归测试。
- 更新生产 systemd 模板：加载独立微信凭据文件，并将商品内容包默认价同步为 `¥1.00`。
- Added the WeChat Mini Program virtual-payment direct-purchase flow for digital content: server-side code2Session, dual HMAC payment signing, `requestVirtualPayment`, idempotent delivery notification handling, and order status polling. Added production configuration placeholders and `docs/WECHAT-VIRTUAL-PAYMENT.md`; the flow remains disabled until WeChat supplies OfferID, live AppKey, ProductID, and delivery-notification configuration.
- Fixed the approved mini-program's production-only `Generation failed` error: WeChat allowed `https://www.lifeyoume.icu`, while the client requested the bare domain and was blocked before reaching the server. All mini-program API, notification, channel, and WebView URLs now use the allowed `www` host; development version `1.0.7` was uploaded successfully.
- Added a regression test that rejects bare-domain mini-program endpoints and verifies all network entrypoints use the configured WeChat request domain.
- Updated the production price policy for the mini-program funnel: the product content pack is now `¥1.00` to satisfy the iOS virtual-payment minimum, while the article and social tools remain `¥0.10`. Verified both the config and generation APIs return the intended per-tool prices.
- Confirmed the remaining WeChat virtual-payment blocker: the mini-program has no OfferID, published ProductID, or live AppKey, and the current account still needs the certified enterprise/individual-business qualification required by WeChat.
- Fixed the mini-program dynamic-price mismatch: the homepage configuration returned the admin value `¥0.10`, while the generation endpoint and result card could still return/display the old `¥9.90` fallback. The production `assistant-tools.mjs` was synchronized to the actual `/lib/` path, the service was restarted, and both endpoints now return `0.10`.
- Updated the mini-program result card to render the current server configuration price and aligned local fallback data to `¥0.10` for all three tools.
- Rebuilt `short-video-studio/apps/miniapp/dist/` after a temporary WeChat DevTools editor buffer was accidentally written into `dist/project.config.json`; the generated file was revalidated as valid JSON with project `zhizhu-guagua` and AppID `wxa087f03ad52dd2bf`. No corrupted config was retained.
- Read the official WeChat mini-program rejection guidance for version `1.0.4`. The generation failure was reproducible with a four-character selling-point value (`1231`): the server correctly requires at least eight characters, while the mini-program only checked for two. The mini-program now applies the same minimum length before sending the request and shows the actionable validation message.
- Recorded the second rejection cause: the submitted package was identified as providing AI Q&A, face-swap video, and AI drawing deep-synthesis services, which are not available to the current individual主体. The current source does not expose those tools; the next submission must use the rebuilt `dist/` package and must not reuse the old package.

### verify

- Production verification: `/api/assistant/config` and `/api/assistant/generate` both return `0.10`; `npm test` passes all 13 tests; `npm run build:weapp` completes successfully.
- `npm run build:weapp` completed successfully in `short-video-studio/apps/miniapp`.
- Production API verification confirmed the original failure response: `400 {"error":"核心卖点至少需要 8 个字符"}`.
- Production API verification with valid input returned `201` and a content preview successfully.

### feat

- Uploaded `short-video-studio/public/official-covers/001-normal-product-7-videos-hero.png` to the official WeChat account material library through the official media API; verified the returned WeChat image URL with HTTP 200. The article remains unsaved and unpublished.
- Created the first official-account article as a WeChat draft with the uploaded cover bound through `thumb_media_id`; verified the draft title, author, body, and cover reference through `draft/get`. No publication was triggered.
- Attempted to publish the verified draft through both the official API and the logged-in web console. The API returned `48001 api unauthorized`; the web console showed “未授权使用切换账号能力”. The article remains an unpublished draft.
- Rebuilt the LifeYouMe management backend as a fixed-viewport control plane with
  dedicated overview, account, product-policy, and audit views. Long tables now
  use scoped search, pagination, internal scrolling, and mobile record layouts
  instead of stacking every module into one continuously scrolling page.
- Added `https://lifeyoume.icu/admin/` as the LifeYouMe control-plane management backend. Operators can enable or disable end-user accounts, reset passwords with immediate session/token revocation, inspect recent management actions, and dynamically turn unified login on or off for each registered product.
- Replaced fixed Nginx SSO gates with database-backed product access policies. When login is disabled, a product homepage opens directly; when enabled, anonymous users are redirected to `auth.lifeyoume.icu`. Policy changes take effect immediately without reloading Nginx.
- Added LifeYouMe unified end-user identity to `lifeyoume-platform`: email registration/login, PBKDF2 password hashing, SQLite users, revocable cross-subdomain HttpOnly sessions, account/logout pages, authenticated user resolution, CSRF protection, login throttling, trusted-return validation, and product-scoped device authorization for Electron, Tauri, PWA, mini-program, and native clients.
- Connected the production entry pages for FRAME/60, 智助乖乖, 隐匣, and Opportunity Factory to the shared SSO gateway. Product APIs, Alipay notifications, Pay Skill endpoints, health checks, and public audit reports retain independent routing; authenticated upstream requests receive the stable LifeYouMe user ID.
- Moved Opportunity Factory's canonical production ownership to `audit.lifeyoume.icu` and documented the root portal, audit compatibility routes, operations/auth/billing boundaries, and unified identity contract across all 16 project READMEs.
- Replaced Novel Video Studio's create-time episode presets with a content-driven adaptation workflow: the system now analyzes full text, chapter boundaries, chapter lengths, and narrative density to produce a whole-book episode map before the user chooses a season number and contiguous episode range.
- Added the `season-review` production gate, dynamic season-selection API, whole-book episode catalog, source-range audit fields, season budget preview, and a 24-episode per-season operational limit without imposing a fixed whole-book episode count.

### verify

- Verified the redesigned backend at 1120x720 and 390x844: the document remains
  viewport-bound, product policy shows seven records per page, and mobile users
  can see policy state and its action without horizontal scrolling.
- Verified the management backend and unified identity with 16 platform tests, including account enable/disable behavior, password replacement, session revocation, policy persistence, audit recording, protected admin controls, and truthful product-detail links.
- Verified the production policy path by changing `privacy-vault` from login-required to anonymous access and back: the public response changed from `302` to `200` and returned to `302` immediately, without an Nginx reload. FRAME/60, audit entry, public reports, and payment callbacks retained their expected behavior.
- Verified unified identity with a temporary production account: registration issued the shared session, `/api/v1/me` resolved the same stable user, and the session opened `/vault/`, `/video/`, and `audit.lifeyoume.icu`; the test user and cascaded sessions were removed afterward.
- Verified unauthenticated product entry pages redirect to `auth.lifeyoume.icu`, while the portal, catalog, public audit reports, Alipay notification path, assistant configuration, and Pay Skill route remain reachable without an accidental SSO redirect.
- Verified the revised workflow with 40 passing tests, including chapter extraction, different plan sizes for different source lengths, no scripts or video before season selection, contiguous range selection, full-season script completion, budget approval, and sequential video submission.

### fix

- Preserved complete source coverage for long novels even when the planning model cannot return every episode in one response: deterministic chapter mapping fills all remaining entries while model output enriches available titles and summaries.
- Versioned Novel Video Studio's PWA shell to v19 so the removed create-time episode selector cannot remain cached in Web or mobile clients.

## 2026-09-09

### feat

- Rebuilt `lifeyoume.icu` as the LifeYouMe product showroom on the existing `lifeyoume-platform` base. The root now provides a real-product hero, six selected products, five product collections, a searchable/filterable 14-item catalog, standardized detail pages, and Catalog Schema v2 with truthful online, beta, preview, lab, and internal visibility states.
- Split the production root portal from the audit product at the Nginx virtual-host boundary: `lifeyoume.icu` now routes to platform port `8800`, `audit.lifeyoume.icu` remains on `8787`, legacy audit paths remain compatible, and `/video/`, `/vault/`, Pay Skill, operations, auth, and billing routes keep their independent owners.
- Replaced Novel Video Studio's short-output creation flow with a season production model: users choose 1, 3, 6, or 12 episodes; the system completes every episode outline and script before rendering; each episode is fixed at five minutes and split into ten ordered 30-second Seedance segments.
- Added production continuity and recovery for Novel Video Studio: each segment uses the prior segment's persisted last frame, episode openings can continue from the previous episode, FFmpeg assembles one episode before the next begins, season video spend requires explicit confirmation, and retries preserve completed work.
- Redesigned Novel Video Studio's recommendation catalog as a responsive cinematic selection shelf with 3–4 desktop columns, compact mobile cards, stronger typography, clearer adaptation signals, and production-oriented actions.
- Deployed Personal Privacy Vault to `https://lifeyoume.icu/vault/` from `/data/app/personal-privacy-vault/current`, using the existing HTTPS Nginx container with a read-only static mount and dedicated security headers while preserving the root portal and `/video/` routes.
- Added a Playwright-based WeChat official-account publisher for twice-daily structured article generation at 08:30 and 17:30, cover upload, persistent login, publish logging, slot-level deduplication, and macOS launchd scheduling. The first login or platform risk confirmation remains an explicit one-time prerequisite.
- Added Markdown-first official-account authoring with a WeChat-compatible styled HTML renderer, a structured first article, a 900x383 cover asset, and a default-disabled publish gate for preview-before-publish review.
- Added a hard three-image minimum for every official-account article, with scene, explanation, and actionable-list visuals included in the first Markdown article; publishing now fails closed when the requirement is not met.
- Fixed the first official-account article to include the LifeYouMe product directory and direct content-pack entry, and added unique-image validation so repeated body images block publishing.
- Upgraded the first official-account cover to a high-quality three-panel editorial visual with a result-led headline and deployed the asset to production.
- Added master-password rotation to the Personal Privacy Vault lock screen and unlocked toolbar. The user must verify the current password before the vault is re-encrypted with a new random salt and derived AES key; no password is written to source or configuration.
- Promoted Novel Video Studio to production-first behavior: fresh installs enter formal production with explicit credential and budget gates, while non-billable planning is available only through an intentional `PRODUCTION_MODE=planning` setting.
- Added `personal-privacy-vault` (“隐匣”), a serverless personal privacy archive with six record categories, custom masked fields, favorites, in-memory search, five-minute automatic locking, and encrypted `.pvault` backup/restore. The master password is never persisted; PBKDF2-SHA-256 derives an AES-256-GCM key and the complete vault payload is encrypted before IndexedDB storage.
- Added a direct "start real generation" upgrade path for Novel Video Studio planning previews, plus in-project MP4 playback and download after FFmpeg assembly.
- Added project-level 5/10/15/30/60-second output duration selection to Novel Video Studio. Seedance receives supported durations up to 30 seconds, while 60-second outputs use two continuous 30-second tasks followed by FFmpeg assembly.
- Replaced Model Operations Studio's long scrolling task history with filter-aware pagination: five rows on standard desktop heights, eight on tall screens, global row numbering, compact page navigation, and a single-screen desktop layout without the redundant recent-output strip.
- Added 5/10/30/60-second video generation presets to Model Operations Studio. Long durations use five-second continuation segments with last-frame handoff and FFmpeg assembly, while generated videos now play in an in-app modal backed by seekable HTTP Range responses.
- Added a curated Novel Video Studio recommendation catalog with 16 work-level verified public-domain Chinese and English classics, language/search filters, rights evidence, original-source links, and one-click project creation.
- Rebuilt the Model Operations Studio home screen around generation work: persisted text/video jobs, live ComfyUI workflow and sampling progress, queue filtering, elapsed time, cancellation, retry, restart recovery, recent output discovery, and direct artifact access now replace the previous host-metrics-first dashboard.
- Expanded `novel-video-studio` to 23 verified sources across Chinese web fiction, public-domain classics, overseas originals, and digital libraries; each source now records its official URL, free mode, registration, Web/download support, advertising, copyright boundary, automation policy, and 2026 availability.
- Added exact licensed-platform `求魔` candidates for Qidian (`2070910`) and QQ Reading, removed Hetushu after it failed the authorized-source review, and blocked `cn-qidianzww.com.cn`, `hetushu.com`, and `www.hetushu.com` from being re-added through configuration.
- Added a maintained free-reading comparison covering all accepted sources, official evidence, current reachability, download formats, exclusions, and recommendations for Chinese web fiction, ad-free reading, classics, and English fiction.
- Added project-level source rescanning so historical projects can apply the latest registry and rejection rules without silently rewriting their prior discovery records.
- Added a production-grade authorized-content ingestion path for commercial novels: TXT/Markdown import, explicit rights declaration, 12 MB validation, isolated full-text persistence, SHA-256 fingerprinting, a 2,000-character preview, and automatic pipeline resume.
- Enabled the approved Alipay mobile website payment capability in production: mobile orders now use `alipay.trade.wap.pay` / `QUICK_WAP_WAP_PAY`, with the existing page-payment fallback retained.
- Added resumable background video jobs: `/api/generate?async=1` returns a persisted job ID, `/api/generate/jobs/:id` exposes progress, and the Web/PWA client resumes polling after users leave the page.
- Production verification confirms the background-job endpoint is deployed, while video rendering remains gated by the missing production model configuration and currently returns an explicit `503` instead of accepting an unusable job.
- Replaced the unavailable legacy model endpoint with Ark Seedance 2.5 asynchronous task creation/polling and MP4 download; production readiness is now true and a real 5-second 16:9 task completed successfully.
- Added WeChat notification integration: miniapp subscription authorization/login binding, official-account OAuth binding, access-token caching, template payload rendering, and completion-triggered sends with explicit configuration-gated fallback.
- Connected the Zhizhu miniapp and official-account entry points to shared assistant configuration: dynamic prices, tool-specific official-account URLs, a miniapp WebView bridge to the article assistant, and live config loading from `/api/assistant/config`.
- Reworked `novel-video-studio` into a two-level multi-project workspace: the default project center supports creation, search, status filtering, visual progress cards, and explicit project entry; source, pipeline, asset, and episode tools are available only inside a selected project, while execution history remains in the global task center.
- Configured `novel-video-studio` task planning to use `glm-5-2-260617` through Ark Chat Completions and video rendering to use Seedance 2.5 (`doubao-seedance-2-5-260628`) by default, with legacy `ARK_TEXT_MODEL` compatibility and model IDs exposed in node/API telemetry.
- Added `model-operations-studio`, a cross-platform local MaaS control plane with model registry, checksum-verified downloads, process lifecycle management, health checks, host telemetry, logs, inference playgrounds, and Electron packaging for macOS, Windows, and Linux.
- Added reproducible Wan2.2-TI2V-5B FP16 and Qwen3.5-9B Q4_K_M deployment recipes, including an MPS-safe Euler/tiled-VAE workflow and a benchmark runner with memory, timing, black-frame, decode-error, and fallback reporting.
- Added an explicit novel-source confirmation gate to `novel-video-studio`: search results now expose title, author, year, language, provider, match score, rights status, and original source link, and no downstream processing starts until the user confirms a specific version.
- Added a fixed six-node production inspector for discovery, ingestion, adaptation, visual design, shot rendering, and assembly; every node persists and exposes its input, output, status, timing, and error details across current and historical projects.
- Added a password-protected `/admin/` operations console for `short-video-studio`: HttpOnly session login, dynamic prices for product/article/social tools, persisted server-side settings, and read-only Alipay order overview.
- Added a password-protected `/admin/` operations console for `short-video-studio`: HttpOnly session login, dynamic prices for product/article/social tools, persisted server-side settings, and read-only Alipay order overview.
- Added a persistent two-level scheduler to `novel-video-studio`: configurable concurrent novel projects, per-project video-shot slots, FIFO queue positions, wait estimates, restart recovery, and queue telemetry APIs.
- Added a cross-platform task center with complete history, status filters, title/source search, 50-row incremental rendering, queue progress, stage progress, timestamps, and historical-project detail restoration.

- Added `short-video-studio/apps/miniapp/`, colocated with the Web, Mobile, and Desktop entrypoints, as a Taro 4.1.9 WeChat mini-program for 智助乖乖 with native Workbench, Records, and Profile tabs, three assistant modes, local history, shared HTTPS generation, and a reserved official virtual-payment action.
- Added the `short-video-studio` `/zhizhu/` workspace for the C-end “智助乖乖” funnel, with product content, public-account article, and social/community assistant previews backed by a shared `/api/assistant/generate` endpoint.
- Expanded `novel-video-studio` into three shared-core editions: a Web control room, an installable mobile PWA with LAN access and offline shell, and a sandboxed Electron desktop app with Application Support storage.
- Added `novel-video-studio`, an automated novel-to-episode production control room with public-domain source discovery, rights gating, story/character/prop/location planning, Ark image and asynchronous video integrations, persistent shot queues, and FFmpeg assembly for 15-minute episodes.
- Added Alipay web payment integration to `short-video-studio`: server-side `pageExec` checkout form, persistent pending orders, signed notification verification, trade query, refund, refund query, close, and neutral return page.
- Added the C-end product content-pack MVP to `short-video-studio`: users can enter a product, audience, selling points, platform, tone, and offer to receive a free title preview plus locally generated titles, scripts, shot lists, hashtags, and a seven-day publishing plan.
- Unified the content-pack experience across the desktop Electron app, mobile PWA, and Web entrypoints, and fixed checkout order persistence to retain the submitted selling points.
- Deployed the Web content-pack entrypoint at `https://lifeyoume.icu/video/` with HTTPS Nginx routing and `https://lifeyoume.icu/video/api/alipay/notify` as the configured production notification URL.
- Fixed content-pack UI clipping introduced by the previous scroll optimization: restored complete page scrolling, reduced hero and form spacing, and kept mobile natural single-column scrolling.
- Hid the native page scrollbar while preserving wheel, trackpad, and touch scrolling.
- Added a stylesheet version query to force clients to load the scrollbar fix instead of stale cached CSS.
- Reworked the desktop content-pack first viewport into a compact fixed workspace so the core input-to-preview-to-unlock flow fits without page scrolling; mobile remains naturally scrollable.
- Tightened desktop typography, field spacing, and button sizing so the content-pack form footer is fully visible within the first viewport.
- Improved narrow-screen flow by hiding the empty preview before generation, keeping the complete input form and preview action in the first mobile viewport.
- Fixed CSS cascade order so the content-pack responsive layout overrides are applied after shared workbench styles.
- Redesigned the content-pack UI as a creator workspace inspired by common Runway/CapCut/Canva patterns: compact header, explicit steps, clearer empty preview state, and stronger primary action hierarchy.
- Configured seller ID `2088122111133366` for Alipay service `API_4BAB0CE91B3743BE`; the production Pay Skill now listens on port `8788`.

### verify

- Verified the LifeYouMe product showroom with 10 passing platform tests, Python/JavaScript/shell syntax checks, Catalog Schema v2 and visual-asset validation, category filtering, detail CTA behavior, no console errors, and overflow-free 1120×720, 390×844, and public-browser layouts. Production checks confirm 200 responses for the portal, catalog, product details, product assets, `/video/`, `/vault/`, `audit.lifeyoume.icu`, and legacy audit routes.
- Verified Novel Video Studio's season workflow with 39 passing tests, including all-content-before-video ordering, one-at-a-time segment submission, within-episode and cross-episode last-frame handoff, budget approval, failed-segment reset, and restart recovery.
- Verified the redesigned recommendation catalog in the packaged Electron app at 1320×828 and an emulated 390×844 viewport: 16 cards rendered, no horizontal or button-text overflow, and no provider placeholder text exposed.
- Verified Personal Privacy Vault with four cryptography tests covering plaintext exclusion, correct-password round trips, wrong-password rejection, fresh-IV updates, and master-password rotation. The production build and dependency audit pass; the public HTTPS route serves HTML and hashed assets, provides Web Crypto and IndexedDB in a secure context, emits no browser console errors, and leaves the root portal and `/video/` healthy.
- Completed a real 5-second Seedance 2.5 run for `西游记`: remote task `cgt-20260909215437-nrn78`, H.264/AAC 1280×720 output, 5.024-second duration, local archival and HTTP Range delivery verified.
- Verified all five duration options, rejected unsupported values, and confirmed 60-second projects split into exactly two 30-second clips; Novel Video Studio now passes 33 automated tests.
- Verified the preflight budget gate prevents every Ark model call when billing is not authorized; Novel Video Studio now passes 31 automated tests.
- Verified pagination across 18 persisted tasks: page two renders rows 06-10, status filtering resets to page one, and 1120×720 plus 2048×1022 layouts keep the task controls and node status visible without desktop page scrolling.
- Verified an 81-frame five-second output at 5.063 seconds, a two-segment ten-second output at exactly 10.000 seconds, application-level video playback with a ready media element, and `206 Partial Content` seeking support.
- Verified the recommendation catalog and API with 30 passing Novel Video Studio tests; desktop and emulated 390×844 layouts expose all 16 works without horizontal overflow, including the complete three-action card controls and seven-destination mobile navigation.
- Verified the task center against real Wan2.2 runs: live progress advanced through prompt parsing, model loading, `3/20` sampling, tiled VAE decode and completion; a running task cancelled cleanly with an empty downstream ComfyUI queue, and a failed task retried to a valid WebM output.
- Rechecked 23 accepted official source domains on 2026-09-09, including redirects and bot protection; the source registry, rejection rules, fallback candidates, rescan endpoint, and platform APIs pass all 28 Novel Video Studio tests.
- Retried the formerly failed `求魔` project and verified two official exact candidates plus 26 source-level traces; source-registry persistence, upstream-block fallback, desktop/mobile trace views, and WCAG checks pass.
- Verified authorized-content file selection, preview and rights gating in the browser, plus full persistence and automatic pipeline continuation in tests; the Novel Video Studio suite now passes 27 tests.
- Verified the project-center, create-modal, enter/return, navigation-gating, filtering, and deep-link flows at 1120×720 and 390×844; both layouts report zero WCAG 2 A/AA violations and the Novel Video Studio suite passes 22 tests.
- Verified the configured Ark request routes, model IDs, and 30-second Seedance task payload without issuing a billable production request; the Novel Video Studio suite now passes 21 automated tests.
- Verified Model Operations Studio with a production build, zero-warning lint, 3 passing tests, macOS arm64 Electron packaging, responsive screenshots, a Qwen3.5 response at 42.71 token/s, a Wan2.2 832x480/49-frame render in 217.49 seconds cold and 154.57 seconds warm with no black frames, decode errors, progressive banding, or saturation growth, and a 41.44-second image-to-video API smoke test.
- Verified the source-review pause/resume flow, explicit non-default candidate selection, all six persisted node artifacts, historical-node fallback, and responsive source controls; the Novel Video Studio suite now passes 19 automated tests.
- Verified production `/video/admin/`: unauthenticated API returns 401, login returns an HttpOnly session, price update persists, order overview loads, and browser verification reached the live Alipay cashier with a `¥9.90` order.
- Verified project concurrency with a real three-project submission against one slot (`1 running / 2 queued`), automatic queue advancement, restart recovery, mobile/desktop task-center layouts, filtering, search, and historical task restoration; 17 automated tests pass.

- Completed the mini-program file/configuration quality gate: all declared pages have three source files, all native TabBar icons exist, and TypeScript imports/types were manually checked. Skill preview startup was attempted but blocked by an expired TRAE preview credential (`TOKEN_EXPIRED`), not by a project compile error.
- Verified the Zhizhu workspace in a real browser: tool switching, form filling, local preview generation, and the disabled/not-integrated payment state; `short-video-studio` now has 10 passing Node tests.
- Completed a full interaction audit of Novel Video Studio across desktop and mobile, covering navigation, filters, asset details, logs, theme, refresh, validation, retry, source links, manifest export, PWA offline startup, accessibility, and media range delivery; 13 automated tests pass.
- Verified all three Novel Video Studio entrypoints, PWA metadata and cache worker, Electron renderer isolation, and shared API behavior with 8 passing automated tests.
- Verified `novel-video-studio` with 5 passing unit tests, an end-to-end 30-shot/900-second demo project, and responsive browser screenshots at 1120×720 and 390×844.
- Verified the checkout button opens the real Alipay sandbox cashier with the `¥9.90` product and price. The sandbox payment itself was not completed.
- Verified all three entrypoints expose the same content-pack form and unlock flow.
- Verified the public page (`200`), content-pack API (`201`), and production checkout form (`201`, `9.90`, payment HTML present) without submitting a payment.
- Verified the return page responds with a neutral payment-confirmation state. Production web-payment signing remains blocked by an authorization mismatch, and a public HTTPS `notify_url` is still required before production readiness.
- Verified the new `/api/content-pack` endpoint, browser form submission, preview rendering, and the checkout handoff into the Alipay sandbox cashier.
- Verified the public Pay Skill endpoint returns the expected pre-payment `400 INVALID_REQUEST` response for invalid input without creating an order or charging money.
- Verified a valid production-shaped request returns `402 Payment-Needed` with a signed payment challenge; no payment was submitted.

### fix

- Versioned Novel Video Studio's frontend assets under PWA cache v18 so a newly deployed HTML shell cannot execute stale JavaScript or CSS from an older product flow.
- Hid unfinished generated-image responses behind designed title covers and added timed cover refresh, preventing white “image is generating” service placeholders from dominating Novel Video Studio's recommendation UI.
- Removed user-facing demo semantics from Novel Video Studio and added a dedicated production-configuration gate so missing Ark credentials cannot be mistaken for a successful production run.
- Fixed the packaged Novel Video Studio app remaining stuck at the render node when a demo preview should be promoted to live generation; retry now upgrades the project runtime, and a missing optional image model no longer blocks Seedance video submission.
- Fixed Novel Video Studio demo projects falsely reporting 30 completed videos and a completed assembly despite having no remote task IDs or MP4. Demo runs now stop as explicit previews with zero generated videos, while live runs enforce billing authorization and the estimated episode budget before any model call.
- Aligned the mini-program build dependency with Taro 4.1.9 by upgrading Webpack from 5.78.0 to 5.91.0.
- Aligned React Refresh with Taro 4.1.9 by upgrading it from 0.11.x to 0.14.x.
- Fixed the mini-program TabBar build by removing unsupported SVG icon paths; the native TabBar now uses the supported text-only configuration.
- Uploaded mini-program experience version `1.0.4` successfully through the official WeChat DevTools; review and production release remain separate steps.
- Attempted to submit experience version `1.0.4` for review; WeChat blocked submission because the mini-program account has not completed主体 verification.
- Re-authenticated the official-account console and confirmed AppID `wx37ed8960d67b51f7`; official template-message access and OAuth-domain configuration remain blocked by platform permissions/configuration.
- Updated the Taro mini-program developer-tool configurations from `touristappid` to the verified production AppID `wxa087f03ad52dd2bf`; no AppSecret was added to the repository.
- Added a production-safe fallback for Alipay mobile checkout: when `alipay.trade.wap.pay` is not authorized (`insufficient-isv-permissions`), mobile orders use the working page-payment flow instead of sending customers to an Alipay error page.
- Switched mobile checkout to Alipay `alipay.trade.wap.pay` with `QUICK_WAP_WAP_PAY`, added return-page status polling and a clear return-to-product action; desktop checkout remains on `alipay.trade.page.pay`.
- Added idempotent paid-order fulfillment: Alipay return handling and async notifications now mark successful orders as fulfilled, and the payment return page directly renders the purchased content pack.
- Made scrollable node input/output inspectors keyboard-focusable with a visible focus state; final Electron and mobile WCAG 2 A/AA audits report zero violations.
- Fixed the production content-pack page to load the persisted admin price through `/api/status`; the header and unlock button now reflect the configured `¥0.90` instead of the former hardcoded `¥9.90`.
- Fixed inactive Novel Video Studio navigation controls by implementing source-library, continuity-asset, and episode-queue views, plus asset filtering/detail, manifest download, retry, and refresh actions.
- Fixed public-domain discovery false negatives by extending provider timeouts and retrying Gutenberg, cleared stale errors after successful retries, synchronized the title field with restored projects, and added a restricted server-side image refresh proxy.
- Added complete ARIA list, tab, tabpanel, current-page, and control-group semantics; the final desktop WCAG 2 A/AA audit reports zero violations, with only contrast checks on partially obscured scroll rows left inconclusive.
- Fixed production Pay Skill activation by removing the invalid systemd environment condition, correcting service-user permissions for the payment virtual environment and Alipay key directory, and restoring the Nginx route and certificate coverage for `audit.lifeyoume.icu`.

## 2026-09-08

### docs

- Added the MetaHuman asset rebuild guide with public repository boundaries, private backup guidance, SHA-256 checksums, rebuild commands, and acceptance gates.
- Updated the workspace README with MetaHuman rebuild documentation and GitHub auto-sync operational notes.

### fix

- Fixed intermittent Alipay discovery `Not logged in` failures by serializing read-only signing, service, and application CLI calls to avoid local credential/log state races.
- Changed GitHub auto-sync from a two-hour interval to a one-hour interval.
- Added a terminal-launched hourly sync loop to avoid macOS Desktop TCC failures from the LaunchAgent path.
- Allowed `.env.example` template files in auto-sync while continuing to block real `.env` files, private keys, certificates, suspected credential contents, and files larger than 95 MB.
- Fixed Opportunity Factory deployment so an already-running systemd service restarts onto the newly installed release.
- Fixed Opportunity Factory's production dashboard to accept both `/admin` and `/admin/`, replacing the browser-native Basic Auth prompt with a form login and secure session cookie while retaining Basic Auth for API clients.

### feat

- Submitted Alipay production signing, created active service `API_4BAB0CE91B3743BE` at `1.99 CNY` per call, brought application `2021006197631772` online, and deployed the Pay Skill service plus proxy route; the runtime now only awaits seller-ID injection before activation.
- Pivoted Opportunity Factory from GitHub adoption audits to a paid enterprise AI POC acceptance and bid-response audit Skill, with six traceable deliverables.
- Added an Alipay A2M pay-per-call service with signed 402 billing, SQLite order persistence, strict payment matching, idempotent fulfillment, and a verified sandbox flow.
- Expanded FRAME/60 into three shared-core editions under `short-video-studio/apps`: an installable mobile PWA with LAN access, an Electron desktop application, and a browser-based Web workspace.
- Added dedicated `/mobile/`, `/desktop/`, and `/web/` runtime entrypoints, mobile offline shell caching, install metadata, Electron lifecycle handling, and platform-aware UI treatment.
- Added `short-video-studio`, a local-first AI video workspace that generates 5, 10, 20, 30, or 60-second MP4 files, supports three aspect ratios, keeps model credentials server-side, and provides preview, download, and local history.
- Added FFmpeg duration normalization so model outputs are measured and trimmed or looped to the requested delivery length.
- Added branded Opportunity Factory favicon and Apple Touch assets based on the product's growth-compass identity.
- Replaced Opportunity Compass's Finder-based history action with an in-app, date-grouped archive that restores each historical opportunity's full execution detail.
- Redesigned Opportunity Compass's seven-stage sidebar as an animated outward-expanding business network and added a live insight-to-compounding growth flywheel.
- Added Opportunity Factory's ¥9.90 WeChat first-payment flow with private QR serving, unique payment notes, buyer payment claims, authenticated receipt confirmation, automatic report unlock, and CNY revenue accounting.
- Extended the commercial funnel to distinguish checkout opens, payment submissions, confirmed receipts, and today's confirmed WeChat payments.
- Added a five-minute macOS production-order notifier so new WeChat payment claims surface for receipt verification without exposing admin credentials.
- Added a one-command private WeChat QR installer that validates the local image, uploads it outside Git, updates production configuration, restarts the service, and verifies health.

## 2026-09-01

### feat

- Added `english-immersion-studio`, an Electron/React/Three.js desktop product for immersive English roleplay with digital employees, CEFR difficulty controls, language analysis, local avatar baking, neural voice playback, and MetaHuman runtime integration.
- Added `avatar-generator-service`, a local Apple Silicon avatar material generation service that repaints rigged GLB assets with Hunyuan3D-Swift/MLX Paint while preserving skeletons, skin weights, and facial morph targets.
- Added `metahuman-renderer`, an Unreal Engine 5.7 renderer project that defines the MetaHuman scene, Pixel Streaming, camera, wardrobe, hair, and avatar state contracts used by English Immersion Studio.

### docs

- Updated the workspace README with the new project catalog entries, quick-start commands, feature summary, changelog convention, and the `AGI` GitHub remote URL.
