# TypeWords 打字记单词

核验日期：2026-12-17（Asia/Shanghai）。

- 入口：`https://lifeyoume.icu/typewords/`，免费免注册；推荐电脑键盘练习。
- 上游：`https://github.com/zyronon/TypeWords`，提交
  `2365041420a50c4dc1c598a46b9527fbc5ee84e7`；本地独立仓库 `typewords/`。
- Nuxt 4 + Vue 3 静态导出，无新增进程、端口或数据库。
- 仓库实际附带 CET-4 2,607 词、新概念第一册 5 篇文章及 5 个 MP3；
  首页继承上游的“50+ 词库”宣传，不能作为本站实际数据数量。
- 学习数据使用浏览器 IndexedDB；未配置 Supabase 云同步。
- GPL-3.0：公开 `LICENSE`、`SOURCE.txt` 与 `typewords-source.tar.gz`，
  源码包包含本地适配修改和锁文件。

## 构建与发布

使用 pnpm 冻结锁文件安装；构建在独立临时目录进行：

```bash
pnpm install --frozen-lockfile
NUXT_APP_BASE_URL=/typewords/ ORIGIN=https://lifeyoume.icu HOST=lifeyoume.icu pnpm generate
python3 deployments/scripts/typewords/build-release.py --build <build-dir> --source typewords
```

构建产物 `.output/public`，发布清单与压缩包 `publication.json`、`dist.tar.gz`。
当前 release：`20261217T160459534172Z-links-clean`，200 个清单文件，28,344,698 字节；
上线后额外生成公开 `publication.json`。

服务器：阿里云 `/data/app/trend-forum/current/.typewords/releases/`。
`typewords -> .typewords/current`；Nginx 静态卷内 `/var/www/trends/typewords/`。
`activate-release.py` 在本产品锁下校验全部 SHA-256 后原子切换 current，保留 previous。
上传包和清单到 `/tmp/typewords-dist.tar.gz`、`/tmp/typewords-publication.json`，
执行本产品的 activation 脚本；运维工具保存在 `.typewords/tools/`。

本地适配：子路径图片、音频与动态 JS 库；站点图标与 canonical；
关闭本域名上的上游统计及缺失 service worker；文章目录数量从 72 改为 5；
单词及文章练习的数字 ID 与路由字符串统一匹配，直接刷新不再因 ID 类型不同跳错入口。

## 路由与验收

遵守 `runbooks/SHARED_NGINX.md`。首次仅追加 `# BEGIN typewords` 范围的
10 条 location；静态资源不存在时返回 404，动态页面回退 `200.html`。
每次发布只切换本产品软链，无需改 Nginx。

- 66 个公网文件实际字节与清单 SHA-256 一致，含词库、文章、JS/CSS、音频、源码包。
- MP3 Range 206、缺失 JS 404；单词/文章/设置/书籍/练习深链接返回 200。
- 12 个既有入口的状态与最终 URL 均与发布前一致。
- 原 142 条 location 保留，新增后 152 条；剔除本产品块后与备份逐字节一致。
  inode `1358688` 保持不变，`nginx -t` 后只 reload；容器 ID 与启动时间不变。
- 真实 Chromium 验证 CET-4 选择、内容加载、学习设置、输入 cancel 后进入 explosive；
  文章列表、正文与正确音频 URL；电脑 1920×1080、手机 375×812 首页无损坏图片或横向溢出。
- 已知限制：刷新可以重新打开当前词库练习页，但当前组可能从首词重新开始，
  未验证逐词断点续练成功。浏览器首次访问/刷新可能阻止自动发音，需要用户操作。
  手机首页能正常访问，原项目明确提醒键盘练习的手机体验不佳。

验证报告：`.typewords/verification.json`、`.typewords/tools/ui-verification.json`、
`.typewords/tools/content-verification.json`。本地副本见 `deployments/records/typewords/`。
首次配置备份：
`/data/app/lifeyoume-platform/deploy/nginx-platform.conf.bak-typewords-1797519302926150641`。

回滚：确认 current 仍指向本次 release，再在 `.typewords/release.lock` 下
原子切换 previous；文件回滚不需要 Nginx reload。撤销路由仅移除本产品块，
不能整份恢复历史共享配置。

## 页面链接清理

移除首页 GitHub 图标、Stars 徽章与源码按钮、关于页与帮助页的仓库链接、
渠道图标及更新记录内仓库地址。14 种语言中的 GitHub 号召与反馈文案同步清理。
页面元数据、站点地址及分享海报二维码使用本站；手机关于页宽度与长文字换行已修正。
保留 GPL 许可证、作者署名和本站对应源码包。

采用 `../scripts/static-release/prepare-delta.py` 与 `activate-delta.py`：
上传变更文件，在产品发布锁下验证当前版本、全部 200 个文件摘要，再原子切换。
未改共享 Nginx、容器、进程、端口或数据。
电脑/手机首页、菜单、关于、帮助、设置、资料、反馈、词库与文章页检查通过；
单词实际输入推进和文章加载通过。跨三个项目的 27 个页面状态检查无 GitHub
链接、图标、展示文案或原站地址。记录见 `../records/repository-links/`。
