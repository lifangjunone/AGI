# QuizLint 1.0.0

2026-12-16 上线 https://lifeyoume.icu/quizlint/ 。腾讯云 /data/app/quizlint 包含 Python CLI、示例题库与部署配置；仅 site/ 中的首页、三份 HTML 报告和缺陷报告 JSON 对外可读。没有上传接口。

- 服务：quizlint.service、quizlint-aliyun-tunnel.service 均由 systemd 管理并已启用开机启动。阿里云与腾讯云各自监听 127.0.0.1:45712。
- 报告来源：在应用目录用 python3 -m quizlint lint 分别读取 examples/defective_bank.json、examples/defective_bank.fixed.json、examples/clean_bank.json，以 --format html --fail-on none -o site/对应文件 输出；缺陷样例额外生成 --format json 报告。
- 排查：先在腾讯云、再在阿里云请求 http://127.0.0.1:45712/defective-report.json，最后请求公网同名文件。示例预期 tool.version 为 1.0.0、summary.findings 为 32、score.value 为 57.1。
- 发布验证：188 项单测通过；公网三份报告及 JSON 已核对，十个既有产品发布前后均返回 200。保留原有 118 项 location 和 inode 1358688，nginx -t 通过后仅 reload。
- 回退：按共享 Nginx 手册从最新配置只移除 BEGIN/END quizlint 区块，校验路由并热加载、回归后停用本产品两个单元。原配置备份 nginx-platform.conf.bak-quizlint-1797405363555610604 仅用于比对。
