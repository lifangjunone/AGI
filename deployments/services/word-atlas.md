# 词光 Word Atlas 部署

最后核验：2026-12-17（Asia/Shanghai）。首次接通：21:14。

## 入口与运行位置

- 公网：`https://lifeyoume.icu/word-atlas/`，公开访问，无需注册。
- 上游：`https://github.com/designfuchen/word-atlas`。
- 本地源码：工作区 `word-atlas/`，保留独立上游 Git 仓库。
- 阿里云版本目录：`/data/app/trend-forum/current/.word-atlas/releases/`。
- 当前版本软链：`.word-atlas/current`；公开软链：`word-atlas -> .word-atlas/current`。
- Nginx 容器内路径：`/var/www/trends/word-atlas/`。
- 运行方式：复用共享 Nginx 已有静态卷，无新增进程、端口、数据库或跨云隧道。
- 学习进度保存在访问者浏览器，不提供跨设备账号同步。

## 构建与发布

上游提交：`a921543afba6b9600030f85617ef0a11c6f4ac55`。
使用 Node.js 22.23.4、npm 10.9.9，依照 `package-lock.json` 安装依赖。
构建前缀必须为 `/word-atlas/`，不能使用默认根路径产物。

首版构建 release：`20261217T130737Z-a921543afba6`，共 37,661 个文件、
665,450,635 字节；上传压缩包为 648,500,421 字节。
线上 `publication.json` 提供完整清单。

在独立临时目录复制源码（排除 `.git`），安装与构建：

```bash
npm ci --registry=https://registry.npmmirror.com
npm run check:atlas
npm test
npm run test:py
ATLAS_BASE=/word-atlas/ npm run build
```

完整发布 `dist/`，包括 `atlas/`、`brand/`、`sfx/`、字体、安装清单和 Service Worker。
同时附上 `LICENSE`、`CONTENT_LICENSE.md`、`ATTRIBUTION.txt` 和运行时依赖许可。
署名为 `Word Atlas contributors — CC BY 4.0`，并保留上游与授权链接。
本次保留上游源码和词库内容，只配置构建路径并补充许可文件。

发布清单逐文件记录 SHA-256、数量、总字节、上游提交和发布时间。
服务器在独立 release 内解包并核对全部摘要，成功后原子切换 `current`。
后续内容发布只切换软链，不修改共享 Nginx；保留上一版 `previous`。

可复用激活脚本：[activate-release.py](../scripts/word-atlas/activate-release.py)。
先上传版本压缩包和清单到阿里云 `/tmp/word-atlas-dist.tar.gz`、
`/tmp/word-atlas-publication.json`，然后上传并执行此脚本。
清单中的 release 必须是全新版本；同名目录已经存在时脚本停止，禁止盲目重试。

## 路由与缓存

仅添加共享配置中的 `# BEGIN word-atlas` 至 `# END word-atlas`，共八条扁平 location：

- `/word-atlas`：跳转到带尾斜杠入口。
- `/word-atlas/`、`index.html`、`sw.js`、`atlas/index.json`、`publication.json`：每次校验缓存。
- `/word-atlas/assets/`：带内容哈希的构建资源，缓存一年且 immutable。
- 其他 `/word-atlas/` 静态资源：缓存七天并支持应用入口回退。

目录入口 `/word-atlas/` 必须使用目录 alias 并指定 `index index.html`。
对末尾斜杠的 URI 使用文件 alias 会触发 Nginx 目录索引拼接，导致首页 500。
首次公网验收已发现并修正，首页恢复 200；首次安装脚本同步修正。

必须遵循 [共享 Nginx 规则](../runbooks/SHARED_NGINX.md)：备份最新配置、盘点路由、
保持无关字节与 inode、`nginx -t` 后仅 `nginx -s reload`。
不得重启或重建 `opportunity_factory_proxy`，不得整份覆盖共享配置。

首次路由脚本：[install-route.py](../scripts/word-atlas/install-route.py)。
仅首次使用；路由已存在时立即停止，不能用于覆盖后续配置。

首次配置备份：
`/data/app/lifeyoume-platform/deploy/nginx-platform.conf.bak-word-atlas-1797513180546485435`。
路由清单为同名 `.routes` 文件。原 126 条 location 保留，追加后 134 条；
剔除新增块与原配置逐字节一致。配置 inode 保持 `1358688`，
`nginx -t` 成功，只执行 `nginx -s reload`。
共享容器未重启或重建，ID 与启动时间保持不变。

首页修正备份：
`/data/app/lifeyoume-platform/deploy/nginx-platform.conf.bak-word-atlas-root-1797513281958372898`。
此修正仅修改本产品目录入口，134 条路由及无关字节完整保留。

服务器保存非公开运维脚本于 `.word-atlas/tools/`，目录权限 700、脚本权限 600。

## 已完成的本地检查

- 词库检查：7,298 词、14,596 例句、7,298 插画、7,298 英音和 7,298 美音，结构错误 0。
- 日常例句音频 7,298 份，雅思例句音频 1,011 份。
- 上游 Node 测试 94 项、Python 测试 11 项通过。
- TypeScript 检查和 Vite 生产构建通过。
- `/word-atlas/` 前缀下电脑与 375×812 手机的六条上游浏览器流程通过：
  今日页、词图搜索与多义查询、开始学习、拼写练习、个人设置、手机导航与布局。
- 本地浏览器补查 `water` 词卡：插画真实加载，英音和美音解码并开始播放，
  收藏在刷新后保留，离线可重开已缓存词卡，Service Worker 范围正确。
- 上游内容检查报告 24 条首例句词干匹配提醒；未改写词库。

## 公网验收

- HTTPS 首页与不带尾斜杠的入口均正常，页面资源引用 `/word-atlas/`。
- 发布清单与服务器当前版本一致，服务器已逐文件验证全部 37,661 份发布内容。
- 34 个公网样本核对 SHA-256 与 MIME，包括全部构建 JS/CSS/字体、词库分块、
  插画、缩略图、英美发音、两类例句音频、Service Worker、安装清单和许可证。
- 英音音频 Range 请求返回 206，`bytes=0-127` 返回准确的 128 字节。
- 原有十个产品入口与部署前状态及最终 URL 一致，全部 200：
  AI Team、FlowFrame、Image、Resume、Vault、Trends、MeYou、Audit、Assist Eval、Play Learn。
- 公网电脑与手机六条核心浏览器流程通过，页面异常 0、意外控制台错误 0。
- 公网 `water` 词卡真实加载图片，英美音频解码并开始播放；收藏在刷新后保留，
  断网仍可访问已缓存词卡。Worker scope 为 `https://lifeyoume.icu/word-atlas/`。
- 已查看电脑与 375×812 手机实际截图，词卡、插画和发音按钮正常。
- 剔除本产品整个路由块后，共享配置与首次备份逐字节一致；
  inode、共享容器 ID 与启动时间不变。

公网验收机器可读记录保存在阿里云 `.word-atlas/verification.json`，位于公开静态目录之外。
离线仅覆盖已缓存的内容，并不代表首次打开时全词库已经下载。

## 回滚原则

首次上线没有上一版。后续发布如需回滚，先确认 `current` 仍是要撤销的 release，
再在本产品发布锁下原子切换至 `previous`，避免覆盖其他并发发布。
静态文件回滚无需 Nginx reload。

如需撤销路由，只按共享配置规则移除本产品范围；不得以整份旧备份覆盖其他产品后续变更。

## 页面链接清理

当前 release：`20261217T160149833422Z-links-clean`，37,660 个清单文件。
移除导航 GitHub 图标、页脚仓库链接、关于页仓库/文档跳转和贡献引导。
词库目录下载改为本站 JSON；社交图片、页面 URL 和 canonical 使用本站。
保留 MIT/CC BY 4.0 许可证、贡献者署名和必要来源说明，词库与音频未修改。

通过 `../scripts/static-release/prepare-delta.py` 与 `activate-delta.py` 发布 13 个变更文件：
在产品锁下检查当前版本、重用未变更文件并校验完整摘要，再原子切换。
共享 Nginx 和容器不变；今日、搜索、多义词、学习、拼写、个人设置与手机导航
六条真实浏览器流程全部通过，页面异常和意外控制台错误均为 0。
桌面/手机的图鉴、关于、练习与个人页无 GitHub 入口或展示文案。
记录见 `../records/repository-links/`。
