# 生产服务部署清单

三个英语产品已清理页面 GitHub 图标、按钮、Stars、页脚、关于/帮助及多语言引导；
TypeWords 原站地址和分享二维码改为本站，手机关于页排版修正。
作者署名、许可证及必要来源记录保留。桌面/手机 27 个页面状态无仓库展示，
搜索下载、学习与打字验证通过，13 个入口均 200；共享 Nginx 配置及容器不变。
详见三个服务文档和 `records/repository-links/`。

2026-12-17：英语词库上线 `/english/`，上游 `lilinji/English` 提交 `6996d60339f2`，19 分类、1,481 份可检索下载资料，全部 1,502 个原文件保留。阿里云共享 Nginx 静态卷，独立版本及原子软链；仅追加八条 location，134 条既有路由及无关字节保留，inode/共享容器不变。电脑/手机筛选分页与 XLSX/PDF 实际下载通过，11 个既有入口均 200。仅供个人非商业学习。见 [服务记录](services/english-vault.md)。

2026-12-17：词光 Word Atlas 上线 `/word-atlas/`，上游提交 `a921543afba6`，完整 7,298 词、插画和英美音频；阿里云共享 Nginx 静态卷、独立版本与原子软链，进度仅在浏览器本地。共享配置仅追加本产品八条 location，126 条既有路由完整保留，配置 inode 与共享容器保持不变。公网电脑/手机六条核心流程及实际播放、收藏持久化、离线词卡通过，10 个既有产品入口均 200。见 [服务记录](services/word-atlas.md)。

2026-12-17：AI 调度员上线 `/play-learn/`，沿用 AI English / AI 文采的阿里云静态版本目录与原子软链发布方式，5 个关卡。共享 Nginx 仅追加本产品两条 location，124 条既有路由及无关配置字节完整保留，10 个既有产品入口回归 200。见 [服务记录](services/ai-play-learn.md)。

2026-12-17：Assist Eval新增WorkBuddy官方OAuth/任务/产物接入入口，保持管理员认证、45713端口及现有数据；仅本产品Nginx区块关闭OAuth访问日志，124项路由保留。本地及生产隔离测试97项通过，真实账户尚未配置授权、真实任务0次。见 [服务记录](services/assist-eval.md)。

2026-12-17：Assist Eval新建项目弹窗排版修复已发布；桌面/手机/横屏四种视口浏览器验证通过，两个静态文件已核对线上摘要，服务/端口/数据库/共享Nginx不变。见 [服务记录](services/assist-eval.md)。

2026-12-16：Assist Eval / EvalBench 1.0 上线 `/assist-eval/`，腾讯云 Python/FastAPI + SQLite，环回端口45713和专用反向隧道，已有平台管理员账号访问。独立主库与合成样例库持久化至 `/var/lib/assist-eval`。见 [服务记录](services/assist-eval.md)。

2026-12-16：[QuizLint](services/quizlint.md) 1.0.0 已上线 `/quizlint/`。腾讯云运行 CLI 并提供只读示例报告；阿里云通过专用隧道代理 45712。

2026-12-16 14:54：AI English新增「5 个元音的短音」，现55场景、174句英文；
release `20261216T065439530-384715f8fcc5`，生成10份音频、复用330份，
公网版本与新增场景核验通过；未修改共享Nginx或重启共享容器。

2026-12-15：[MCP Sentinel](services/mcp-sentinel.md) 0.1.0 上线 `/mcp-sentinel/`，腾讯云 systemd + 45711 专用隧道。公开数据仅为合成样例。

2026-12-15 V2：`/cv-small-models/highlight-web/` 更新精细检测与位置/外观跟踪，
增加丢失纠正继续、目标框回放和连续候选评分；只更新腾讯云静态文件，
无Nginx/端口变更。模型仍为YOLO11n，真实比赛精度尚待授权视频验收。

2026-12-15 20:34：AI English增量发布至54场景、169句英文，
338个音频引用（330份去重文件）；阿里云SSH恢复，公网版本及索引核验通过。
release `20261215T123443693-b76a927f91d7`；未修改共享Nginx或重启共享容器。

2026-12-15：CV Small Model Radar 新增公网在线剪辑 Demo
`/cv-small-models/highlight-web/`，首页自动剪辑栏目提供入口。
模型及运行时由腾讯云静态服务提供，视频分析/候选生成/WebM导出运行在访问者浏览器，无视频上传接口。未变更共享Nginx或生产端口。

2026-12-15 20:02：CV Small Model Radar 原域名 `/cv-small-models/` 已接通，
腾讯云45710只读服务通过专用反向SSH隧道由阿里云代理。自动剪辑报告在线，
共享Nginx仅更新本项目块，既有路由保持、nginx -t通过及代表性入口200。
未改DNS/TLS；电脑本地模型Demo仍留本机，不上传比赛视频。

2026-12-15：CV Small Model Radar 静态调研站已部署腾讯云，
`cv-small-model-radar.service` / `127.0.0.1:45710`，
目录 `/data/app/cv-small-model-radar/site/cv-small-models`。
原域名 `https://lifeyoume.icu/cv-small-models/` 的阿里云入口不可达，尚未恢复；
本机转发 `http://localhost:18771/cv-small-models/` 可查看。无云端视频上传或推理，
未改 DNS/TLS/共享 Nginx。详见 services/cv-small-model-radar.md。

2026-11-30 22:08：AI English增量发布至38场景、114句、228份正常/慢速音频；
新增网上订酒店（住宿），公网版本及新场景索引核验通过，未修改共享Nginx。

2026-11-26 22:20：AI English增量发布至37场景、111句、222份正常/慢速音频；
新增天气和穿衣（游玩交流），公网版本及新场景索引核验通过，未修改共享Nginx。

2026-11-26 18:20：AI English增量发布至36场景、108句、216份正常/慢速音频；
新增购物进阶、早餐和外卖、入境进阶；公网版本及访问统计脚本核验通过，
统计库quick_check=ok，未修改共享Nginx。

2026-11-26 17:19：AI English增量发布至33场景、99句、198份正常/慢速音频；
新增旅途结束告别，公网版本核验通过，未修改共享Nginx。

2026-11-26 12:10：AI English增量发布至32场景、96句、192份正常/慢速音频；
新增拍照和打卡，公网版本核验通过，未修改共享Nginx。

2026-11-26 11:58：出口成章升级为“古人接话局”产品级 UI，首页改为
真实情景先接一句、古人踢馆、反馈拆招与话术牌收集；6 位古人高手、
27 张话术牌、11 道练习。桌面/手机核心流程和代表性既有入口回归通过，
未修改共享 Nginx。见 services/ai-wencai.md。

2026-11-26 11:08：AI English增量发布至31场景、93句、186份正常/慢速音频；
新增突发小状况，公网版本核验通过，未修改共享Nginx。

2026-11-25 21:54：AI English增量发布至30场景、90句、180份正常/慢速音频；
新增看演出和球赛，公网版本核验通过，未修改共享Nginx。

2026-11-25 20:38：出口成章 AI 文采静态学习站上线，入口
`/ai-wencai/`，3 则古人趣事、16 句场景名句、6 道接话练习；
共享 Nginx 仅追加 scoped location，目标页和代表性既有入口回归 200。
见 services/ai-wencai.md。

2026-11-25 17:50：AI English增量发布至29场景、87句、174份正常/慢速音频；
新增逛市场和超市、退房和离开，公网版本核验通过，未修改共享Nginx。

2026-11-25 16:52：AI English增量发布至27场景、81句、162份正常/慢速音频；
新增礼貌用语、飞机上，公网版本核验通过，未修改共享Nginx。

2026-11-25 15:49：AI English增量发布至25场景、75句、150份正常/慢速音频；
新增跟团和一日游、小费和换钱、上网和手机卡、海滩和度假村，公网版本核验通过。

2026-11-25 更新：AI English 当前21场景、63句、126份音频；新增底座
`/admin/#heat` 匿名访客/访问/学习开始与完成统计，Portal/Ops已部署，
独立统计库english-usage.db，未修改共享Nginx。见services/ai-english.md、
services/lifeyoume-platform.md。

最后核验：2026-11-16（Asia/Shanghai）

状态说明：

- `腾讯云`：应用已迁移，阿里云仅保留入口或回滚副本。
- `阿里云`：仍在入口机实际运行。
- `静态`：由阿里云 Nginx 直接读取文件或轻量静态服务。
- `待确认`：运行中但未确认是否仍有真实公网流量。

## 已迁移到腾讯云

状态照新增于 2026-11-18：[`服务文档`](services/status-capsule-photo.md)。
入口 `/status-capsule/`，端口 `45620`，Tencent systemd + Docker，
镜像 `status-capsule-photo:20261118-webp`。已修复 PNG 权限和不完整传输导致的 502；首屏图片压缩至 232KB（约减少99%）、分离缩略图与展柜/详情预览；收藏卡展柜与独立结果页在线；
未配置图像模型，目前仅返回生成提示词。首页/结果页/健康检查及八个既有入口回归 200。

| 服务 | 公网地址 | 入口端口 | 腾讯云运行方式 | 权威数据 | 状态 |
| --- | --- | ---: | --- | --- | --- |
| CV Small Model Radar | `/cv-small-models/`、`/cv-small-models/highlight-web/` | 45710 | systemd只读静态服务 + 反向隧道 | 静态报告、浏览器ONNX模型 | 腾讯云；在线选人/候选剪辑Demo，不上传视频，90分钟真实比赛与手机性能未验收（2026-12-15） |
| LifeYouMe English TTS | MaaS `/v1/audio/speech` model=`lym-tts-english` | 43282（仅 Docker 内网） | 独立 Docker | VITS LJSpeech ONNX / 受限应用 Key | 109MB 英语小模型，1 CPU、512MiB 上限；实测约213–326MiB；已为 AI English 生成正常/慢速60份WAV，不改原中文模型或共享Nginx（2026-11-24）；见 `services/maas.md` |
| StaffDeck | `/ai-team/` | 45173 | systemd | SQLite | 腾讯云；0.6.1 外部任务恢复版、工作台、问答页、执行记录/代码高亮、广场卡片、引导/账号弹窗、管理资源、广场轻量会话运行时、英文词典按语言加载、完整英文体验、全局 CSS 清理、手机管理端响应式及可滚动 44px 触控侧栏、独立登录/注册页 44px 触控、字段级中英文校验与错误无障碍、身份服务连接失败自助重连、注册密码常驻提示与说明文字对比度修复、公共首页语义/键盘焦点/44px 开源链接及认证链路中英文切换、认证回调状态播报和失败恢复、登录/注册唯一主标题与动态浏览器标题、问答首轮断线草稿恢复、手机工作台真实折叠导航、320px 广场双行头部及全链路 44px 触控、账户菜单统一账号与安全入口已上线（2026-10-30） |
| StaffDeck SSO | `/ai-team/auth/*` | 45174 | systemd | StaffDeck SQLite | 腾讯云 |
| MeYou API | `meyou.lifeyoume.icu` | 43180 | Docker Compose | PostgreSQL、LifeYouMe MaaS | 腾讯云；已切 MaaS `lym-chat-quality`，独立 Key、浅色 Admin、真实 JSON/thinking 影子验证通过（2026-10-30） |
| MeYou Worker | 无公网端口 | 内网 | Docker Compose | PostgreSQL、Redis | 腾讯云；保留固定 Worker 镜像，通过 API 委托 MaaS |
| MeYou PostgreSQL | 无公网端口 | Docker 内网 | Docker Compose | Docker Volume | 腾讯云 |
| MeYou Redis | 无公网端口 | Docker 内网 | Docker Compose | Docker Volume | 腾讯云 |
| LifeYouMe MaaS | `maas.lifeyoume.icu` | 43280 | Docker Compose | Docker Volume JSON | 腾讯云；Chat/托管TTS在线；完整核验状态筛选、模型测试按Deployment隔离；Embeddings、外部TTS、图像生成与图片理解尚无对应供应商模型，release 20261030120000（2026-10-30） |
| LifeYouMe TTS Runtime | MaaS Docker 内网 | 43281 | Docker Compose | 只读 ONNX + 缓存卷 | 腾讯云；sherpa-onnx VITS，单并发有限队列 |
| MapProof | `/mapproof/` | 45210 | systemd + Docker | 无服务端业务数据 | 腾讯云；Mermaid 本地渲染、规则验图、关键路径、反馈环复核、工具化审稿台 UI 和 Markdown 报告，release `20261102T173358`，UI/UX 工作台重构已上线（2026-11-02） |
| Astro Fate Matrix | `/astro-fate/` | 45330 | systemd + Docker | LifeYouMe MaaS、JSON 测算记录、Numerologist 术数引擎 | 腾讯云；多维度星座/八字/姻缘/桃花方位 Web 产品，MaaS 应用 `astro-fate` 授权 `lym-chat-quality`，已上线星点网省份热度、后台测算记录统计、游客 3 次免费额度与 LifeYouMe 注册/Billing 引导；已融合自有 `Numerologist_skills` 紫微斗数/奇门遁甲专业引擎；首页已升级缘分方向引导、四维合参星盘融合、真实中国国界 SVG 点亮版星点网、营销热度指数和折叠排行；公网 `/astro-fate/api/analyze` 已确认 `source=maas` 且 `professional.label=四维合参`（2026-11-11） |
| 牛马嘴替 | `/niuma/` | 45410 | systemd + Docker | LifeYouMe MaaS、匿名使用统计 JSON | 腾讯云；中文打工人发疯解压 H5，已接入 MaaS 应用 `niuma-mouthpiece` 授权 `lym-chat-quality`；当前为五种不同输入方式的办公室解压关卡（18:00 下班冲刺、碎需求、戳会议、退黑锅、长按驱幽灵），包含非血腥卡通攻击手感、连击与“怒气蓄力—全场清退”大招。第 1 关是 18 秒三跑道电梯逃生：躲开临时会议、老板@你等随机障碍，赶在电梯关门前逃离。MaaS 嘴替是每关可选战利品，领取才计入匿名访客前 20 次免费额度，第 21 次返回 402；统计不保存原文。Billing 当前未启用真实 checkout，额度耗尽页准确标注“付费开通正在准备”。release `20261112T134606Z` 公网完整通关、响应式和代表性既有入口回归通过（2026-11-12） |
| AI 可见性体检 | `/ai-visibility/` | 45530 | systemd + Python | LifeYouMe MaaS、无持久业务数据 | 腾讯云；中文 AI 搜索/Agent 可见性检测工具，检查公开 URL 的页面状态、robots.txt 中 GPTBot/ClaudeBot/PerplexityBot/Google-Extended/Bytespider 等规则、meta robots、canonical、llms.txt 和可读正文长度；通过 MaaS `lym-chat-quality` 生成中文诊断、优先修复建议和 llms.txt 草稿，模型失败时本地降级。Aliyun 共享 Nginx 仅追加 `/ai-visibility/` scoped location；公网检测 `https://lifeyoume.icu/` 返回 `diagnosis.source=maas`、评分 96；代表性既有入口回归 200（2026-11-13） |
| Indie Five | `/typewriter/`、`/mind-blobs/`、`/emoji-motion/`、`/agent-avatar/`、`/feihua-map/` | 45540 | systemd + Python | LifeYouMe MaaS、无持久业务数据 | 腾讯云；五个从个人小项目方向复刻出的独立子项目：复古打字机互动玩具、非战斗 Blob 花园小游戏、Emoji 微动效实验室、会随主题换装的 Agent 头像、播客地点地图 Lite。`/emoji-motion/`、`/agent-avatar/`、`/feihua-map/` 的建议/识别/抽取接口已接入 MaaS `lym-chat-quality`；公网五路径 200，三个 API `source=maas`，代表性既有入口回归 200（2026-11-13） |
| 命运分身今日时运 | `/destiny-persona/` | 45560 | systemd + Python venv | 匿名免费/付费额度、订单、脱敏记录 JSON | 腾讯云；0.5.1 六十甲子今日卡与支付宝次数包版。每访客免费 3 次，灵感包 ¥6.90/10 次、常用包 ¥19.90/50 次；订单 15 分钟有效，支付宝回跳自动查单、短时轮询并在到账后恢复生成。支付代码和沙箱链路已完成，生产商户配置未开通时按钮禁用。无 MaaS 调用，不保存完整原始输入。共享 Nginx 未改动（2026-11-17） |

## 仍在阿里云运行

| 服务 | 入口或路径 | 本地端口 | 运行方式 | 建议 |
| --- | --- | ---: | --- | --- |
| TypeWords 打字记单词 | `/typewords/` | 静态 | Nginx + 版本化静态文件 | 阿里云；CET-4 2,607 词、5 篇新概念文章及音频，推荐电脑；release `20261217T160459534172Z-links-clean`，页面仓库入口清理及手机关于页修正，刷新可能重开当前组；见 `services/typewords.md` |
| 英语词库 English Vocabulary Vault | `/english/` | 静态 | Nginx + 版本化静态文件 | 阿里云；19 分类、1,481 份资料，原始文件搜索筛选与下载；release `20261217T155955188352Z-links-clean`，页面仓库入口清理，个人非商业学习；见 `services/english-vault.md` |
| 词光 Word Atlas | `/word-atlas/` | 静态 | Nginx + 版本化静态文件 | 阿里云；7,298 词、完整插画与英美音频，学习进度仅在浏览器；release `20261217T160149833422Z-links-clean`，页面仓库入口清理，六条浏览器核心流程通过；见 `services/word-atlas.md` |
| AI 调度员 · 玩中学 AI 和 agent | `/play-learn/` | 静态 | Nginx + 版本化静态文件 | 阿里云；5 个关卡，进度仅保存在浏览器 localStorage；release `20261217T070927949-656dda807082`，公网文件摘要与代表性既有入口回归通过（2026-12-17）；见 `services/ai-play-learn.md` |
| 古人接话局 / 出口成章 | `/ai-wencai/` | 静态 | Nginx + 版本化静态文件 | 阿里云；真实情景先接一句、古人踢馆、反馈拆招与话术牌收集，6 位古人高手、27 张话术牌、11 道练习；学习进度仅保存在浏览器 localStorage；release `20261126T035817-df05e1db979d`，桌面/手机核心流程与代表性既有入口回归 200，未修改共享 Nginx（2026-11-26）；见 `services/ai-wencai.md` |
| AI English | `/ai-english/` | 静态 | Nginx + 版本化静态文件 | 阿里云；分步学习，38场景、114句、228份MaaS音频；分类筛选/分组/全站搜索；底座 `/admin/#heat` 匿名访问和学习统计在线；release `20261130T140849206-a558948e0595` 公网核验通过；未改共享Nginx（2026-11-30）；见 `services/ai-english.md` |
| LifeYouMe Portal | `/`、`/products`、`/products/<id>` | 8800 | systemd | 保留入口机；2026-11-10 已补齐缺失 showroom 模块与样式，目录及 23 个可访问详情页恢复 200；生产访问策略关闭的详情保持 404 |
| LifeYouMe Ops | `/admin/`、`ops.*` | 8801 | systemd | 保留入口机；支持管理员登录后在 `/admin/#security` 自助改密，旧管理员会话随凭据版本更新而失效；底座后台已接入星命矩阵统计入口（2026-11-11） |
| LifeYouMe Auth | `auth.*` | 8802 | systemd | 保留入口机；`/account` 支持普通用户验证当前密码后自助改密，成功后撤销全部 Web 会话、设备 Token 与待兑换设备码 |
| LifeYouMe Billing | `billing.*` | 8803 | systemd | 保留入口机 |
| Opportunity Factory / Audit | `audit.*` | 8787 | systemd | 后续单独迁移 |
| Pay Skill | `/api/pay-skills/` | 8788 | systemd | 与 Audit 一起评估 |
| Product Image Studio | `/image/` | 4188 | systemd | 第二批迁移候选 |
| Decision Studio | `/decision/` | 8810 | systemd | 第二批迁移候选 |
| Story Studio | `/story-studio/` | 4361 | systemd | 第二批迁移候选 |
| Short Video Studio | `/video/` | 4321 | systemd | 第二批迁移候选 |
| FlowFrame | `/flowframe/` | 4390 | systemd | 第二批迁移候选 |
| Model Radar | `/models/` | 4417 | systemd | 第二批迁移候选 |
| Second Me | `/second-me/` | 4395 | systemd | 第二批迁移候选；未保存修改产品内关闭保护 release 20261030T035006Z（2026-10-30） |
| Skill Radar | `/skills/` | 4398 | systemd | 低优先级 |
| Duix | `/duix/` | 4396 | systemd 静态服务 | 低优先级 |
| Trend Forum | `/trends/` | 静态 | Nginx + 6h timer | 阿里云；Technology Exploration 22 榜单缓存合并 + 固定 Horizon 内容增强，站内详情、stale 降级与 90 分钟任务已部署（2026-11-02）；见 `services/trend-forum.md` |
| Game Hub | `/games/` | 静态 | Nginx | 保留 |
| Travel Frame | `/travel-frame/` | 静态 | Nginx | 保留 |
| Privacy Vault | `/vault/` | 静态 | Nginx | 保留 |
| Resume Forge | `/resume/` | 静态 | Nginx | 保留 |

## 历史或待确认

| 服务 | 当前情况 | 操作要求 |
| --- | --- | --- |
| `mirror_backend` | 阿里云容器运行，但共享 Nginx 未发现公网路由 | 确认无人使用后再停，不迁移 |
| 阿里云旧 StaffDeck | 已停止并禁用 | 保留临时回滚文件，禁止与腾讯云同时写 |
| 阿里云旧 MeYou 四容器 | 已停止，`restart=no` | 保留卷和最终备份，禁止形成双主 |

## 更新要求

迁移、停用、端口或域名变化后，必须更新本清单并链接到对应
[`services/`](services/) 文档。
