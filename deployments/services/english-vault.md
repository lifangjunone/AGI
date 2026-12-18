# 英语词库 English Vocabulary Vault

核验日期：2026-12-17（Asia/Shanghai）。

## 入口与运行位置

- 公网：`https://lifeyoume.icu/english/`，个人非商业学习，免费免注册。
- 上游：`https://github.com/lilinji/English`；提交 `6996d60339f21501efb7796a959165e083b5a7f5`。
- 本地上游源码：`english-lilinji/`，保留独立 Git 仓库。
- 上游为资料仓库，没有可启动的 Web 应用。本站增加中文目录、分类与文件名搜索、
  格式筛选、排序、分页和原始文件下载；不提供词条内容搜索或自动 Anki 转换。
- 19 个学习分类，1,481 份学习资料：949 XLSX、3 XLS、15 TXT、406 PDF、108 DOCX。
- 全部 1,502 个上游原始文件保持不变并发布至 `files/`，含原始说明、海报与演示文件。
- 原资料声明为 CC BY-NC-SA 4.0，仅供个人非商业学习，并保留原作者与出版方权利。
  页面保留资料整理者署名、许可与版权说明；必要来源信息保存在 `ATTRIBUTION.txt`。
- 阿里云版本：`/data/app/trend-forum/current/.english/releases/`。
- 当前版本：`.english/current`；公开软链：`english -> .english/current`。
- Nginx 内路径：`/var/www/trends/english/`，复用现有静态卷，无新增进程、端口或数据库。

## 构建与发布

适配页面位于 `deployments/apps/english-vault/`，不修改上游资料。

```bash
python3 deployments/scripts/english-vault/build-site.py \
  --source english-lilinji --output /tmp/english-build-<unique>
```

构建生成 `site/`、`publication.json` 和 `dist.tar.gz`。
脚本为每个原始路径生成 UTF-8 百分号编码下载 URL，并为 JS/CSS 添加内容哈希。
发布清单记录全部文件 SHA-256、数量、字节、上游提交和独立版本号。

首版：`20261217T144451Z-6996d60339f2`，1,507 份发布文件、550,886,762 字节；
压缩包 533,472,954 字节。另在服务端生成公开的 `publication.json`。

将压缩包与清单上传至阿里云 `/tmp/english-dist.tar.gz` 和
`/tmp/english-publication.json`，再执行
[`activate-release.py`](../scripts/english-vault/activate-release.py)。
脚本在独立 release 内安全解包、校验全部摘要，成功后在发布锁下原子切换软链。
同名 release 已存在时停止，禁止盲目重试。

## 共享路由与缓存

首次使用 [`install-route.py`](../scripts/english-vault/install-route.py)，
仅追加 `# BEGIN english-vault` 至 `# END english-vault` 八条 location：

- `/english` 跳转尾斜杠入口；`/english/` 使用目录 alias 与 `index index.html`。
- 入口、目录 JSON、发布清单每次校验缓存。
- 哈希 JS/CSS 缓存一年且 immutable。
- 原始资料缓存七天，明确返回 attachment，支持 Range。
- 未找到的文件返回 404，不回退为网页；关闭目录自动列表。

必须遵循 [`SHARED_NGINX.md`](../runbooks/SHARED_NGINX.md)：
备份最新配置并盘点路由，保持无关配置字节及 bind inode，`nginx -t` 后仅 reload。
不能覆盖整份共享配置，不能重启或重建 `opportunity_factory_proxy`。
后续内容发布只切换本产品软链，无需再修改 Nginx。

## 验证工具与结果

服务端运行 [`verify-public.py`](../scripts/english-vault/verify-public.py)，
核对入口、目录、资源与五种原始资料的实际 SHA-256、下载头、Range、404、
11 个已有产品入口、配置无关字节、inode 与容器 ID/启动时间。
非公开结果保存至 `.english/verification.json`。

[`verify-ui.cjs`](../scripts/english-vault/verify-ui.cjs) 在真实 Chromium 中验证
1440×900 与 375×812 的分类、格式、搜索、空结果、清除、排序、分页、
XLSX/PDF 下载文件名和摘要、布局溢出及控制台错误。
运行时设置 `PLAYWRIGHT_MODULE` 和 `CHROMIUM_EXECUTABLE`，传入构建目录。

生产验证已通过：

- 服务端逐文件校验全部 1,507 份发布文件；公网首页、目录、全部 JS/CSS、署名文件、
  五种格式的资料样本 SHA-256 均一致；PDF Range 返回 206，缺失文件返回 404。
- 电脑与手机上述八组交互通过，XLSX/PDF 实际下载文件名及摘要一致；
  两种视口无横向溢出、页面异常或意外控制台错误。已查看首屏与手机资料列表截图。
- 11 个既有入口均为 200，最终 URL 与部署前一致：AI Team、FlowFrame、Image、
  Resume、Vault、Trends、Assist Eval、Play Learn、Word Atlas、MeYou、Audit。
- 原 134 条 location 保留，追加后 142 条；剔除本产品块后与首次备份逐字节一致。
  配置 inode `1358688` 保持不变，`nginx -t` 通过，仅执行 reload。
- 共享容器 ID `05ce73d2a9e650f4a8b8224561eab4e8f7a4cd0c223831b383925b6b23b62779`
  与启动时间 `2026-12-15T11:57:45.242142869Z` 不变。

首次备份：
`/data/app/lifeyoume-platform/deploy/nginx-platform.conf.bak-english-1797518936713405429`，
同名 `.routes` 为既有路由盘点。运维脚本与浏览器结果保存在 `.english/tools/`，
目录权限 700、文件权限 600；服务器验证结果权限 600。

## 回滚

首次上线没有上一版。后续先确认 current 仍是目标 release，
再在 `.english/release.lock` 下原子切换到 previous，避免覆盖并发发布。
文件回滚无需 Nginx reload；撤销路由只移除本产品块，不能整份恢复历史配置。

## 页面链接清理

当前 release：`20261217T155955188352Z-links-clean`。
移除页眉与使用说明的仓库跳转；目录 JSON 的来源字段改为作者文字，
不再向目录界面提供仓库 URL。原始资料、作者署名、许可证与版权说明保持。

通过 `../scripts/static-release/prepare-delta.py` 与 `activate-delta.py` 发布：
只上传入口 HTML 和目录 JSON，重用未变更文件，验证全部 1,507 个摘要后切换版本。
电脑/手机的搜索、分类、格式、排序、分页、空结果和 XLSX/PDF 实际下载摘要通过；
无 GitHub 链接或展示文案，无横向溢出和页面异常。共享 Nginx 和容器不变。
记录见 `../records/repository-links/`。
