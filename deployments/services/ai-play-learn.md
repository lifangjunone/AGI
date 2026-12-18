# AI 调度员 · 玩中学 AI 和 agent 部署

最后核验：2026-12-17（Asia/Shanghai）。

## 入口与运行位置

- 公网：`https://lifeyoume.icu/play-learn/`，公开访问，无需登录。
- 源项目：工作区 `ai_play_learn/`。
- 阿里云宿主目录：`/data/app/trend-forum/current/.play-learn/`。
- 公开软链：`/data/app/trend-forum/current/play-learn -> .play-learn/current`。
- Nginx 容器内路径：`/var/www/trends/play-learn/`。
- 运行方式：复用共享 Nginx 已有静态卷；无新增后端、端口、数据库或隧道。
- 进度仅保存在浏览器 localStorage `playlearn-progress-v1`。

## 当前发布

首次上线于 2026-12-17 15:09（Asia/Shanghai）。

- release：`20261217T070927949-656dda807082`。
- source version：`656dda807082`（完整摘要见线上 `publication.json`）。
- catalog version：`fd5daa6e42a7`。
- 5 个关卡：上下文窗口、工具调用、任务拆解、任务说明、验证与谄媚。
- 发布文件：`index.html`、`app.js`、`style.css`、`catalog.json`、`catalog-data.js`、`publication.json`。
- 发布脚本和源内容目录不放入公开 release。

## 后续发布

前置条件：本机 Node.js、Python 3、tar、scp、curl 和可用的 `ssh aliyun`；
服务器 Python 支持 `tarfile` 的 `filter="data"`（当前为 Python 3.12.3）。
`scripts/publish.mjs` 自动校验并构建索引、上传版本、核验文件摘要、原子切换软链，
最后比对公网 `publication.json`。内容摘要未变化时跳过上传。

在工作区根目录执行以下命令，让发布临时目录留在 `/tmp`：

```bash
release_work=$(mktemp -d /tmp/play-learn-deploy.XXXXXX)
cp -R ai_play_learn "$release_work/app"
node "$release_work/app/scripts/publish.mjs"
```

成功时输出“已发布”及 release；首次路由现已安装，后续不要再使用 `--bootstrap`。
更新静态内容无需修改共享 Nginx，也无需 reload 或重启容器。
发布后核对公网版本，并按 `publication.json.manifest` 核对五个资源的 SHA-256。

## 首次路由安装与安全证据

使用项目已有 `scripts/install-route.py`，只在共享配置中追加
`# BEGIN play-learn` 至 `# END play-learn` 范围：

- `location = /play-learn`：跳转带尾斜杠的地址。
- `location ^~ /play-learn/`：静态 alias，配置 no-store 和基础响应头。
- 备份：`/data/app/lifeyoume-platform/deploy/nginx-platform.conf.bak-play-learn-20261217T070937Z`。
- 原路由清单：备份路径加 `.routes` 后缀。
- 原配置 SHA-256：`a0d36d135aa123e574f6f080ceed4562dbfbe88e38a0b39716cfb2cd5fe4892a`。
- 原 124 条 location 完整保留，追加后 126 条；剔除新增块后与备份逐字节一致。
- 配置 inode 保持 `1358688`；`nginx -t` 成功，只执行 `nginx -s reload`。
- 共享容器 ID 与启动时间保持不变，未重启或重建。

## 验证结果

- `/play-learn/` 与无尾斜杠入口跳转后均为 200。
- 五个公开资源的 SHA-256 与线上发布清单完全一致；catalog 包含 5 关。
- `/ai-team/`、`/flowframe/`、`/image/`、`/resume/`、`/vault/`、`/trends/`、
  `/ai-english/`、`/ai-wencai/`、`meyou.lifeyoume.icu`、`audit.lifeyoume.icu`
  在发布前后均为 200（跟随正常跳转）。
- 本轮验证部署、资源完整性与既有路由；未进行浏览器逐关交互验收。

## 回滚

首次发布没有 previous，不可调用 previous 回滚。未来版本发布后，
`current` 指向当前 release，`previous` 保存上一版。
需要回滚且已确认目标时，在阿里云执行：

```bash
python3 /data/app/trend-forum/current/.play-learn/activate-release.py <当前release> --rollback
```

脚本检查 current 仍为指定 release 后才切换，避免覆盖并发发布。
回滚静态资源不需要 Nginx reload。若需撤销首次入口，只可按共享 Nginx
安全规则处理本产品 scoped block；禁止用整份历史备份覆盖后续其他产品变更。
