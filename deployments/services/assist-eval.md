# Assist Eval / EvalBench 1.0

上线及验证日期：2026-12-16。

## WorkBuddy 官方产品 API 接入（2026-12-17）

- 接入页面：`https://lifeyoume.icu/assist-eval/workbuddy.html`，保持平台管理员认证。OAuth 回调为 `https://lifeyoume.icu/assist-eval/api/integrations/workbuddy/callback`；所需权限 `user.task.invokable user.task.readable`。官方开发者平台 `https://open.workbuddy.cn`。
- 新增 `app/workbuddy.py`、接入页面和 JS，工作台支持从接入运行定位评分/费用记录。OAuth 凭据用 Fernet 加密存于现有 SQLite，密钥在 `/var/lib/assist-eval/workbuddy.key`，权限0600；后续备份必须同时保存库、密钥及上传文件。新增依赖 `cryptography==46.0.3`。服务仍为单 Uvicorn worker，已有反向隧道、端口和状态目录不变。
- DOC-03、XLS-02、MTG-02 各两次串行运行；只传原始测试素材，无答案或评分细则。提交结果未知不自动重发；人工审批；原生文件验证后 E3，执行日志不冒充录屏或 E4。401 只读查询/采集最多刷新后重试一次。网关地址无法确认产物基址时停为待取回，禁止拼造端点。部署中或重启后中断任务仅手动取回，不自动重发。
- 为避免 OAuth code 落日志，systemd ExecStart 增加 `--no-access-log`，Nginx 仅在本产品 `location ^~ /assist-eval/` 中增加 `access_log off`。发布前后124项路由、配置inode1358688和所有无关配置字节保留，`nginx -t`通过，仅reload共享代理；新摘要 `a0d36d135aa123e574f6f080ceed4562dbfbe88e38a0b39716cfb2cd5fe4892a`。
- 本地及生产运行时隔离库均97项测试通过（5个弃用警告）；Chromium 1440/390/320px无横向溢出，配置保存、密钥清空、未授权禁运行、授权跳转和模拟审批已验证。腾讯云及阿里隧道页面/JS摘要与本地一致；公网未登录仍跳管理登录。Image、FlowFrame、MCP Sentinel、Resume、Vault发布前后状态和最终地址一致。

当前配置/授权均为false，真实 WorkBuddy 运行0次，未产生API费用；97项测试使用模拟远端响应，不能作为真实API跑通证据。尚待管理员填写开发者应用 Client ID/Secret并完成账户授权，再执行真实六次试跑并核对账单。原有1个项目保留，生产未写入验收项目或合成运行。

代码、原systemd、SQLite在线快照及上传目录备份：`/data/app/backups/assist-eval-workbuddy-1797476777662983349`。备份时尚无WorkBuddy密钥。应用回退只恢复该备份的代码和systemd并重启本产品；保留状态库与后续产物，数据库新增wb表对旧代码无影响。不要覆盖已有业务数据。

Nginx备份：`/data/app/lifeyoume-platform/deploy/nginx-platform.conf.bak-assist-eval-workbuddy-1797476771441803651`，同前缀`.routes`文件记录路由清单，仅用于比对，禁止全量覆盖共享配置。保留关闭OAuth访问日志的设置，即使回退应用。

## 新建项目弹窗布局维护

弹窗字段采用上方标签、下方控件；费用字段在宽屏两列、小于等于480px时一列；弹窗高度受视口约束并允许内部滚动。样式仅作用于 `#project-modal`，独立文件 `app/static/css/project-modal.css?v=20261216-1`，由工作台HTML引用。此次只发布这两个静态文件，不重启服务、不变更数据库或共享Nginx。

2026-12-17 发布完成：真实 Chromium 无头浏览器在1440×900、390×844、320×568、844×390验证标签在控件上方、无弹窗横向溢出、双列/单列切换、取消与重开；临时独立数据库中创建项目并核验名称和费用成功。桌面及320px截图人工检查通过。生产未创建测试项目。腾讯云服务及阿里云隧道返回文件摘要与本地一致，公网登录保护仍正常；未使用真实管理员会话做公网交互测试。

本次旧HTML备份：`/data/app/backups/assist-eval-modal-1797474193022286397/workbench.html`。如需回退，仅恢复此HTML；新增CSS可保留。共享Nginx摘要前后同为 `a5f7b8b7dd6c669545601f4be563ac996eba153424274397c57e37c389e42d08`。

## 入口与账号

https://lifeyoume.icu/assist-eval/ 。首次访问重定向到 https://lifeyoume.icu/admin/ ，使用已有平台管理员账号登录后重新打开评测台。平台 admin Cookie 由 Auth 校验，不新增或更改账号。当前作为管理员共用评测台，原应用不提供按个人隔离的多租户数据和评审角色身份系统。

主库初始为空，含6款参评产品和24个任务；合成运行仅在独立样例库中，不生成虚假的正式排名。原功能包含建项目、上传证据、自动校验、盲评分和仲裁、对比及HTML报告。

## 运行与数据

- 本地源码：`assist-eval/`，来源 `/Users/bytedance/Downloads/assist-eval.zip`。
- 腾讯云：`/data/app/assist-eval`；独立 `.venv`，Python 3.14，FastAPI 0.141.1 / Uvicorn 0.44.0，依赖安装自 requirements.txt。
- `assist-eval.service`：动态非特权用户、只读应用目录，监听 `127.0.0.1:45713`，512MiB内存上限。
- `StateDirectory=assist-eval`，数据库和上传证据在 `/var/lib/assist-eval`（systemd DynamicUser 可能实际映射至 `/var/lib/private/assist-eval`）。更新代码时保留该目录。不要在生产运行 `app.seed` 或 `scripts/demo.py`，两者会重置数据。
- `assist-eval-aliyun-tunnel.service`：腾讯云主动连接阿里云，创建阿里云 `127.0.0.1:45713`，两服务开机启动。

## 入口路由

共享Nginx只新增 BEGIN/END assist-eval 区块：无尾斜线跳转、内部管理员校验、公开重置接口403，以及主应用代理。全部页面/API要求管理账号，拒绝跨来源浏览器请求，上传限制128MiB；不对公网开放腾讯云端口。

页面导航、资源、API、报告预览及下载改用相对路径，根入口跳转为相对 leaderboard.html，同时兼容本地根路径启动。未修改业务评分口径。

## 验证结果

- 腾讯云隔离临时库完整测试79项通过，3个依赖弃用警告。
- 素材SHA256校验85/85通过；七个页面及引用的CSS/JS HTTP成功。
- 24个任务、6款参评产品、空主库项目列表、带合成标记的独立样例库均确认。
- 公网未登录页面/API跳转管理登录；内部认证路径404；重置入口403。
- 原有120项路由与配置inode1358688保留，nginx -t通过，仅reload。
- AI Team、FlowFrame、Image、Resume、Vault、Trends、CV Small Models、MCP Sentinel、QuizLint、MeYou、Audit共11个既有入口，发布前后最终均200。
- 尚未用真实管理员账号进行公网浏览器交互验收；应用功能由服务器隔离API测试覆盖。

## 排查、更新和回退

1. 腾讯云检查 `systemctl status assist-eval.service assist-eval-aliyun-tunnel.service`，`curl -fsS http://127.0.0.1:45713/api/health`。
2. 阿里云使用相同环回URL检查隧道；公网未登录跳转为正常保护行为。
3. 更新前备份代码与SQLite（使用SQLite在线备份或停本产品服务后备份整个状态目录，包含上传文件）；只同步 app、data 和 deploy。仅重启本产品，主库存在时不会重置。
4. 回退路由只从最新配置移除本产品标记块，保持其他字节和inode；nginx -t通过后reload并复测其他产品，再停用本产品两个单元。不得全量覆盖共享配置。

入口首发备份：`/data/app/lifeyoume-platform/deploy/nginx-platform.conf.bak-assist-eval-1797417497438210641`，仅用于比对。`deploy/install_route.py` 仅供首次安装，检测已有路径会中止。
