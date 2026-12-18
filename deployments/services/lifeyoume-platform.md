# LifeYouMe 平台基座

## 2026-11-25 AI English 使用统计

- 底座 `/admin/#heat` 新增“英语学习 · 访问统计”，管理员登录后可查看。
- 最近24小时、7天、累计：匿名独立访客、页面访问、学习访客、开始与完成次数；
  累计场景明细按 scene ID 展示。浏览器标识不是跨设备真实人数。
- Portal 新增 `POST /events/ai-english`，现有根路由直达 Portal，无 Nginx 改动。
- 数据独立 SQLite：`/var/lib/lifeyoume-platform/english-usage.db`；
  浏览器随机标识经 HMAC 后保存，不保存 IP、UA、录音、搜索词。
- event ID 重试去重，每浏览器每日200事件上限；仅允许三类事件，
  body 最大2KB，检查 Origin；公开埋点无法保证防伪和绝对真实人数。
- JS尊重 Do Not Track，无存储时不上报；失败不影响学习。
- 更新 app.py、english_stats.py，仅重启 Portal/Ops；Auth/Billing及共享代理不动。
- 备份 `/data/app/backups/english-stats-20261125/app.py`、SQLite在线备份auth.db，
  integrity_check=ok；未替换原 auth_store.py。
- 验证真实网页 page/start/complete 请求和存储、匿名后台保护、
  后台统计HTML渲染；仅删除明确标识的本次QA记录，未删除真实访客记录。
- 测试：新增统计用例通过；平台36项中35项通过，原产品数量断言
  25 vs 实际36失败，与本次功能无关，未改无关断言。
- 共享Nginx hash保持
  `36f8b2aeae9e0f75cb95c006ca87d7ac92a12c5db9fa53e90042475049f0b811`。

最后核验：2026-11-11（Asia/Shanghai）

## 入口与运行位置

2026-11-16：修复平台共享证书过期，证书续签至 2027-02-14，
启用每日两次 `lifeyoume-platform-cert-renew.timer`。原每日任务维护的是
另一个双域名证书，未覆盖实际 platform lineage。详见
[`平台共享 TLS`](../runbooks/PLATFORM_TLS.md)。共享 Nginx 配置未变化，
只 reload，公网 TLS 严格校验和代表性产品回归通过。

| 角色 | 公网入口 | 阿里云本地端口 | systemd 服务 |
| --- | --- | ---: | --- |
| Portal | `https://lifeyoume.icu/` | 8800 | `lifeyoume-platform@portal.service` |
| Ops | `https://lifeyoume.icu/admin/` | 8801 | `lifeyoume-platform@ops.service` |
| Auth | `https://auth.lifeyoume.icu/` | 8802 | `lifeyoume-platform@auth.service` |
| Billing | `https://billing.lifeyoume.icu/` | 8803 | `lifeyoume-platform@billing.service` |

应用目录为 `/data/app/lifeyoume-platform`，统一认证数据库为
`/var/lib/lifeyoume-platform/auth.db`。数据库由 systemd `StateDirectory`
提供可写持久化空间；应用目录在服务沙箱中只读。

## 管理员凭据

- 管理后台账号名由 `.env` 中的 `OPS_ADMIN_USER` 定义。
- 环境变量中的密码哈希只用于首次初始化和兼容回退。
- 可变管理员密码保存在认证数据库的 `platform_admin_credentials` 表中。
- 管理员可登录 `https://lifeyoume.icu/admin/#security` 修改自己的密码。
- 修改密码会增加凭据版本并立即使全部旧管理员 Cookie 失效。
- 修改动作写入 `admin_audit`，但任何文档和日志都不得记录密码或哈希。

### 生产核验（2026-10-30）

- `https://lifeyoume.icu/admin/` 登录页和改密前端资源在线，浏览器加载无脚本错误。
- Ops 与 Auth 健康检查均为 `200`，四个平台代理角色均处于 active 状态。
- 生产认证库已存在 `platform_admin_credentials` 表和有效凭据记录。
- 线上 `app.py`、`auth_store.py`、`portal.js`、`portal.css` 与工作区改密实现
  的 SHA-256 一致，本次无需再次发布或重启服务。
- 本地隔离数据库的 HTTP 回归测试覆盖：旧密码登录、当前密码校验、修改成功后
  退出、旧 Cookie 失效、旧密码拒绝、新密码登录成功。测试不会读取或修改生产密码。

数据库备份必须同时复制主文件及有效的 WAL 状态，优先在停服窗口使用 SQLite
在线备份命令，禁止只复制一个可能处于写入中的 `auth.db`。

### 管理员改密交互与可访问性增强（2026-10-30）

已对 `https://lifeyoume.icu/admin/#security` 进行第二轮可用性增强：

- 当前密码、新密码、确认密码及显示/隐藏控制均达到至少 `44px` 高；
- 每个显示按钮保留对应字段名称，并通过 `aria-controls`、`aria-pressed`
  表达控制关系和显示状态；
- 新密码与当前密码相同、两次新密码不一致时，在提交前提供字段级校验；
- 服务端返回当前密码错误后，将焦点移回当前密码字段，设置
  `aria-invalid=true`，并显示与该字段直接关联的就地错误；
- 保存期间禁用提交按钮并显示“正在保存…”，避免重复提交；
- 静态资源版本提升为 `portal.css?v=8`、`portal.js?v=10`，避免已有浏览器
  继续复用旧缓存。

验证证据：

- 平台 `32/32` 自动测试通过，Python 编译、JavaScript 语法和 diff 门禁通过；
- 隔离临时认证库的 Playwright 合同覆盖桌面与 `390×844` 手机视口，
  不读取或修改生产密码；
- 三个密码输入框和显示按钮实际高度均为 `44px`，手机页面
  `documentWidth=viewportWidth=390`；
- 键盘焦点顺序为当前密码、显示当前密码、新密码、显示新密码、确认密码、
  显示确认密码、提交按钮，全部具有至少 `2px` 可见焦点环；
- 公网匿名登录页在桌面和手机均加载新资源，无失败请求、控制台错误或横向溢出；
- Admin、AI Team、Image、FlowFrame、Resume、Vault、Trends、MeYou、Audit
  代表性入口均返回 `200`，四个平台 systemd 角色均为 `active`。

本次未修改共享 Nginx，仅重启 `lifeyoume-platform@ops.service`；发布后
`NRestarts=0`。生产文件回滚目录：

`/data/app/backups/lifeyoume-platform-accessibility-20261030T043852Z`

发布前认证库 SQLite 在线备份（`PRAGMA integrity_check=ok`）：

`/data/app/backups/lifeyoume-platform-auth-20261030T043852Z.db`

## 2026-10-30 普通用户统一账号自助改密

已在 `https://auth.lifeyoume.icu/account` 上线普通用户“账号与安全”页面。
用户登录统一账号后可自行修改密码，不需要管理员代为重置。

安全行为：

- 必须验证当前密码，新密码至少 12 位、两次输入一致，且不能与当前密码相同；
- 改密成功后撤销该账号全部 Web 会话、设备 Token 和尚未兑换的设备码；
- 当前 SSO Cookie 同时清除，随后跳回登录页，要求使用新密码重新登录；
- 管理员重置普通用户密码时采用相同的设备码失效边界；
- 页面支持密码管理器、允许粘贴，并为字段错误、显示密码按钮和键盘焦点提供
  完整的无障碍语义。

发布与验证：

- 发布前对 `/var/lib/lifeyoume-platform/auth.db` 执行 SQLite 在线备份，
  `PRAGMA integrity_check=ok`；
- 平台 `34/34` 自动测试、Python 编译、JavaScript 语法及 diff 门禁通过；
- 匿名访问 `/account` 会 `303` 跳转统一登录页，登录页和云内 8802 均为
  `200`；
- 仅重启 `lifeyoume-platform@auth.service`，Portal、Ops、Billing 未重启；
- 四个平台角色发布后均为 `active` 且 `NRestarts=0`；
- 未修改共享 Nginx。

生产文件 SHA-256：

```text
2e339376cc41e49d7b8a1efbe08236062df87de443e6530dce42dce8f6cfb872  platform/app.py
a5aefcc504aea9e4b34387b8d899a58a3dede2dbe3288132541725036fdcd35c  platform/auth_store.py
8a888537d9073b83b5bcae28c11d7c5286918c872e7e4159f6e4a9a64c0749b9  platform/assets/portal.js
9f895c0363fe20d0c20625927da050cb72f1ad06698f826dac10870e1e582975  platform/assets/portal.css
```

应用文件与认证库回滚备份：

`/data/backups/lifeyoume-platform/20261030T064200Z-account-password`

## 发布注意

### 2026-11-11 星命矩阵统计入口接入底座后台

- 在 `https://lifeyoume.icu/admin/` 登录后的后台顶部外部入口区，新增
  “星命矩阵统计 · 测算记录”链接，指向
  `https://lifeyoume.icu/astro-fate/admin.html`。
- 本次只更新 `platform/app.py` 并重启 `lifeyoume-platform@ops.service`；
  未修改共享 Nginx、Portal、Auth、Billing 或认证数据库。
- 发布前备份线上 `app.py` 到
  `/data/app/backups/lifeyoume-platform-20261111T141122Z-astro-admin-link/app.py`。
- 本地平台 `36/36` 自动测试、Python 编译和部署脚本语法检查通过。
- 发布后四个平台服务均为 `active`，Ops `NRestarts=0`；
  `/admin/` 返回 200，`/astro-fate/admin.html` 匿名访问保持 302 受保护跳转；
  Astro Fate、Image、FlowFrame、Resume、Vault、Trends 代表性入口回归正常。

### 2026-11-10 产品目录与详情页 502 修复

- 原因：线上 `app.py` 延迟导入 `showroom`，发布清单却遗漏
  `platform/showroom.py` 和 `platform/assets/showroom.css`。请求抛出
  `ModuleNotFoundError` 并关闭连接，Nginx 返回 502；`/healthz` 仍返回 200。
- 定向补齐上述两个文件；使用当前线上代码和产品注册表预渲染全部公开详情，
  未替换 `app.py`、注册表或认证库。
- 只重启 `lifeyoume-platform@portal.service`；未操作 Ops、Auth、Billing 或共享代理。
- `/products` 与 23 个可访问详情页返回 200；`decision-studio` 在生产认证库中
  已关闭，详情按策略返回 404，未更改其访问策略。
- 回归首页、后台、Resume、Vault、FlowFrame、Image、Video、AI Team、
  Trends、MeYou、Audit：跟随正常登录/路径跳转后均为 200。
- 四个平台服务均 active；共享 Nginx SHA-256 在修复前后不变。
- 故障现场与配置校验记录：
  `/data/app/backups/lifeyoume-showroom-repair-20261110T081231Z`。
- 修正工作区发布脚本：显式打包和安装展厅模块，缺模块/样式时提前中止；
  发布前检查目录与全部公开详情的渲染，服务健康后执行 HTTP 页面烟测。
  新增部署清单回归测试，避免只验证进程存活。

平台代码更新不需要修改共享 Nginx。单独发布管理员或认证功能时：

1. 备份当前应用文件和认证数据库。
2. 更新 `platform/app.py`、`platform/auth_store.py` 及相关静态资源。
3. 只重启受影响的 `ops`、`auth` 角色。
4. 验证 8801、8802 健康检查和管理后台登录页。
5. 回归 MeYou 管理后台统一保护以及代表性现有产品入口。

共享入口规则仍以
[`../runbooks/SHARED_NGINX.md`](../runbooks/SHARED_NGINX.md) 为准。
