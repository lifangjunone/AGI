# CV Small Model Radar 部署

最后核验：2026-12-15（Asia/Shanghai）

## 公网与运行位置

- 公网：`https://lifeyoume.icu/cv-small-models/`
- 在线剪辑 Demo：`https://lifeyoume.icu/cv-small-models/highlight-web/`，首页 `#auto-highlights` 提供入口。
- 原域名已于2026-12-15恢复并接入腾讯云应用，公网首页与报告200。
- 当前运行：腾讯云 `/data/app/cv-small-model-radar/site/cv-small-models`
- 服务：`cv-small-model-radar.service`，只监听 `127.0.0.1:45710`。
- 临时查看：本机 SSH 转发 `http://localhost:18771/cv-small-models/`。
- 转发命令：`ssh -N -L 127.0.0.1:18771:127.0.0.1:45710 tencent`
- 电脑本地剪辑 Demo：`http://localhost:18770/`；不运行在腾讯云、不上传用户视频。
- 静态源项目：工作区 `cv-small-model-radar/`
- 容器可见静态目录：阿里云 `/data/app/trend-forum/current/cv-small-models`
- Nginx 容器内路径：`/var/www/trends/cv-small-models`
- 共享 Nginx scoped location：`/cv-small-models/`

这是一个只读静态站，由独立静态服务进程提供，无数据库或视频上传接口。
在线 Demo 接收访问者本地文件，仅在其浏览器中解码、ONNX 推理和 WebM 导出，不保存用户视频。

## 部署方式

页面文件从工作区 `cv-small-model-radar/` 同步到腾讯云
`/data/app/cv-small-model-radar/site/cv-small-models/`；阿里云旧静态副本不再是线上来源：

- `index.html`
- `README.md`
- `data/model_matrix.csv`
- `data/dataset_matrix.csv`
- `docs/cv-small-model-survey.md`
- `notes/source_links.md`

共享 Nginx 只追加并维护以下明确范围：

- `location = /cv-small-models`
- `location ^~ /cv-small-models/`

不得替换、重建或整体生成
`/data/app/lifeyoume-platform/deploy/nginx-platform.conf`。

## 本次发布记录

- 2026-12-15 V2：在线Demo精细分区/局部检测、4FPS、位置/速度/分区外观跟踪、短暂丢失恢复与人工纠正继续、背景平移补偿和连续窗口候选、目标框预览/导出。只更新本项目静态文件，不改Nginx/端口/服务。回归测试覆盖身份锚定、歧义、遮挡、评分和相机平移；8秒合成视频32/32采样关联成功，非真实比赛精度指标。
  公网Chrome复测通过选人、32点分析、目标预览自动停止、WebM导出与390px无横向溢出；无页面错误、无上传请求。导出VP8 480×640、125帧可解码。Image/FlowFrame/AI Team/Resume/Vault/Trends均200。
  回滚备份：腾讯云 `/data/app/cv-small-model-radar/highlight-web-backup-Df8JESq1/highlight-web/`。

- 2026-12-15：新增 `highlight-web/` 在线分享 Demo（YOLO11n ONNX、ORT Web WASM同域名资源），首页自动剪辑栏目增加入口。访问者浏览器本地分析和导出；服务器只提供静态资源。修复 WASM模块绝对路径与视频加载监听，未修改共享Nginx、端口、DNS或TLS。

- 2026-12-15 20:02（Asia/Shanghai）：原域名 `/cv-small-models/` 已切为
  阿里云 Nginx → `127.0.0.1:45710` 反向隧道 → 腾讯云同端口只读服务。
  隧道 `cv-radar-aliyun-tunnel.service`。仅更新本项目标记块，
  116个location顺序保持不变，无关字节保持一致，inode1358688未变。
  备份 `nginx-platform.conf.bak-cv-tencent-20261215T120157Z`。
  nginx -t通过，只reload；主站、AI Team、FlowFrame、Image、Resume、
  Vault、Trends、MeYou、Audit回归200。未改DNS或TLS。

- 2026-12-15：完整调研静态站已部署到腾讯云，原路径 `/cv-small-models/`
  保留；首页、完整自动剪辑报告与健康检查 200。通过 systemd 自动启动，
  内存约10MB，无模型推理、无上传接口。未修改共享 Nginx/DNS/TLS，
  原域名恢复仍待入口恢复或用户授权域名入口迁移。

- 2026-12-15：本地新增个人高光自动剪辑市场/端侧调研
  `docs/auto-highlight-survey.md`、首页栏目及电脑本地 ONNX Demo。
  发布未完成：本机 SSH Aliyun 超时，公网 HTTPS 超时，Tencent 到入口机亦不可达。
  不宣称在线内容已更新；未修改共享 Nginx、未重启任何生产服务。
  待入口机恢复后仅同步 index.html、README.md、报告和 Demo README；
  不上传 `.venv`、模型、用户视频或输出。

- 2026-11-23：补充“多人场景下单人物识别”数据集矩阵，新增
  `data/dataset_matrix.csv`，覆盖 Person Search、Person ReID、MOT/Crowd
  Tracking 三类数据集；仅同步静态文件，未修改共享 Nginx。
- 备份：
  `/data/app/lifeyoume-platform/deploy/nginx-platform.conf.bak-cv-small-models-20261120T062927Z`
- 修复备份：
  `/data/app/lifeyoume-platform/deploy/nginx-platform.conf.bak-cv-small-models-fix-*`
- 配置文件 inode 发布前后保持 `1358688`。
- 已执行 `docker exec opportunity_factory_proxy nginx -t`。
- 已执行 `docker exec opportunity_factory_proxy nginx -s reload`。
- 未重启或重建 `opportunity_factory_proxy` 容器。

## 验证

发布后验证：

- 在线Demo公网Chrome端到端：15秒合成运动测试视频，检测选人 → 生成1段候选 → 下载WebM；无页面错误、无POST上传请求。输出VP8、640×853、250帧，可解码。此测试只验证功能，不代表真实儿童比赛准确率。
- `https://lifeyoume.icu/cv-small-models/`：200
- `https://lifeyoume.icu/cv-small-models/data/model_matrix.csv`：200
- `https://lifeyoume.icu/cv-small-models/data/dataset_matrix.csv`：200
- `/ai-team/`：200（跳转到 chat 后）
- `/flowframe/`：200
- `/image/`：200
- `/resume/`：200（未登录跳转 auth）
- `/vault/`：200
- `/trends/`：200
- `https://meyou.lifeyoume.icu/`：200
- `https://audit.lifeyoume.icu/`：200
