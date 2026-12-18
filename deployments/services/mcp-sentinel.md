# MCP Sentinel 0.1.0

2026-12-15 验证：https://lifeyoume.icu/mcp-sentinel/ 。公开只读；SQLite 仅含 fixtures/risky 合成扫描，勿接入私人历史数据库。CLI 扫描与 stdio 探针不对外提供接口。

- 源码：工作区 mcp-sentinel/。腾讯云运行目录 /data/app/mcp-sentinel，Python 标准库，无第三方运行时依赖。
- 服务：mcp-sentinel.service 与 mcp-sentinel-aliyun-tunnel.service 开机启动。腾讯应用与阿里云隧道均绑定 127.0.0.1:45711。单元文件及入口安装脚本在项目 deploy/。
- 排查：依次在腾讯云和阿里云执行 `curl -fsS http://127.0.0.1:45711/healthz`，然后检查公网 `/mcp-sentinel/healthz`。正常为 status=ok、version=0.1.0。
- 首发检查：109 项单测通过。公网列表、扫描详情及 SARIF 2.1.0 均对应同一批 10 条结果。既有 116 项路由保留，Nginx 语法通过、原 inode 保持、仅 reload。九个既有产品入口变更前后最终均为 200。
- 回退：按共享 Nginx 手册在最新配置仅移除 BEGIN/END mcp-sentinel 区块；核对无关路由、nginx -t、reload、复测后再停用本产品两个单元。首发入口备份 nginx-platform.conf.bak-mcp-sentinel-1797348305176414021（仅用于比对）。
