# 出口成章 · AI 文采部署

最后核验：2026-11-26（Asia/Shanghai）

## 2026-11-26 产品级 UI 重构

release `20261126T035817-df05e1db979d` 已上线，产品视觉与体验升级为
“古人接话局”：

- 首页从内容目录改为“真实情景—先接一句—古人踢馆—拆解招法—收话术牌”。
- 今日一局使用真实 `snow-flour` 练习与谢道韫内容，不展示占位数据。
- 三个预设回答提供不同反馈，也支持用户自己写一句；空输入会聚焦输入框。
- 收下话术牌后写入原有 localStorage 进度，刷新后数量保留。
- 信息架构调整为今日一局、话术牌、练习册、古人高手；原 hash 深链、
  故事、开放题、选择题和复习逻辑保持可用。
- 当前内容为 6 位古人高手、27 张话术牌、11 道练习、11 个分类。
- 视觉采用夜蓝演播厅、朱橙揭晓、奶黄台词区、薄荷绿收获状态；
  宋体只用于古人名句，趣味主要来自真实场景和反馈。
- 正式 release 不包含 `design-review/` 原型与截图。

桌面 1440×900、手机 390×844、reduced-motion、选择/揭晓/收牌、
自定义空输入、选择题解析、故事收牌和 hash 路由焦点均通过。
公网入口、catalog 与正式 CSS 为 200；代表性既有产品入口全部回归 200。
本次未修改共享 Nginx、未 reload 或重启共享容器；配置 inode 仍为 `1358688`。
前一 release `20261125T123909-083f4fb5af8b` 保留为 `.ai-wencai/previous`。

## 公网与运行位置

- 公网：`https://lifeyoume.icu/ai-wencai/`
- 静态源项目：工作区 `ai_wencai/`
- 阿里云宿主目录：`/data/app/trend-forum/current/.ai-wencai/`
- 公开软链：`/data/app/trend-forum/current/ai-wencai -> .ai-wencai/current`
- Nginx 容器内路径：`/var/www/trends/ai-wencai/`
- 共享 Nginx scoped location：`/ai-wencai/`

这是一个纯静态诗词典故和聊天接话学习站，无后端进程、无端口、无数据库、无用户输入上传。
学习进度只保存在用户浏览器 localStorage `wencai-progress-v1`。

## 内容与构建

内容源位于 `ai_wencai/content/`：

- `content/stories/`：古人趣事
- `content/phrases/`：话题弹药库
- `content/drills/`：接话练习

构建命令：

`node ai_wencai/scripts/build-catalog.mjs`

构建会校验必填字段、ID 唯一、分类合法、交叉引用和选择题唯一最佳答案；
成功后生成 `catalog.json` 与 `catalog-data.js`。

## 发布记录

2026-11-25 首次上线：

- release：`20261125T123909-083f4fb5af8b`
- 内容：3 则古人趣事、16 句场景名句、6 道接话练习、10 个分类
- 入口：`https://lifeyoume.icu/ai-wencai/`
- 共享 Nginx 只新增 `# BEGIN ai-wencai` 范围：
  - `location = /ai-wencai`
  - `location ^~ /ai-wencai/`
- 备份：`/data/app/lifeyoume-platform/deploy/nginx-platform.conf.bak-ai-wencai-20261125T123745Z`
- 配置文件 inode 发布前后保持 `1358688`
- 已执行 `docker exec opportunity_factory_proxy nginx -t`
- 已执行 `docker exec opportunity_factory_proxy nginx -s reload`
- 未重启或重建 `opportunity_factory_proxy` 容器

## 验证

发布后验证：

- `https://lifeyoume.icu/ai-wencai/`：200
- `https://lifeyoume.icu/ai-wencai/catalog.json`：200
- `https://lifeyoume.icu/ai-wencai/app.js`：200
- `https://lifeyoume.icu/ai-wencai/style.css`：200
- `/ai-team/`：200（跳转到 chat 后）
- `/flowframe/`：200
- `/image/`：200
- `/resume/`：200（未登录跳转 auth）
- `/vault/`：200
- `/trends/`：200
- `/ai-english/`：200
- `/cv-small-models/`：200
- `https://meyou.lifeyoume.icu/`：200
- `https://audit.lifeyoume.icu/`：200

前一版静态 release `20261125T123714-45e188250ebd` 保留为 `.ai-wencai/previous`。

## 回滚

静态内容回滚无需修改 Nginx。可在阿里云将 `.ai-wencai/current` 软链切回历史 release，
再验证 `https://lifeyoume.icu/ai-wencai/`。

如需移除入口，必须按共享 Nginx 安全规则只删除 `# BEGIN ai-wencai` 到
`# END ai-wencai` 范围，并在 `nginx -t` 与代表性既有产品回归通过后 reload。
