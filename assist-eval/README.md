# 个人助理 AI 产品评测台 EvalBench（MVP v1.0）

线上入口：https://lifeyoume.icu/assist-eval/ 。首次访问需在平台 `/admin/` 登录管理员账号，然后重新打开此入口。部署配置位于 `deploy/`，服务器、持久化目录和回退方式见工作区 `deployments/services/assist-eval.md`。生产使用45713端口；下方8123为原开发环境约定。线上禁止调用重置接口，首次启动仅初始化空主库和独立合成样例库。

一个**离线可跑、无外部服务、无 LLM、无付费 API** 的个人助理 AI 产品评测台。
用受控任务 + 证据包 + 双人盲评，对 6 款 MVP 产品做可审计、可复算的横向评测，并产出可打印为 PDF 的 HTML 报告。

- 后端：FastAPI + SQLite（标准库 sqlite3），评分口径全部在服务端强制执行
- 前端：原生 HTML/CSS/JS，沿用内容包设计稿的 tokens 与组件风格，无构建步骤
- 数据：`data/content/` 为只读内容包（产品、十维、24 任务、Rubric、scoring-guide、fixtures、schema/type）

---

## 1. 快速开始

要求 Python 3.11+（开发与验证环境为 Python 3.13）。

```bash
cd assist-eval

# 1) 虚拟环境与依赖
python3 -m venv .venv
.venv/bin/pip install -U pip
.venv/bin/pip install -r requirements.txt

# 2) 导入种子数据（主库 var/evalbench.db + 隔离样例库 var/evalbench_sample.db）
.venv/bin/python -m app.seed

# 3) 启动服务（固定使用 8123 端口）
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8123
```

打开：

| 页面 | 地址 |
| --- | --- |
| 产品排行榜 | http://127.0.0.1:8123/leaderboard.html |
| 产品详情 | http://127.0.0.1:8123/product.html?id=doubao_work |
| 评测任务库 | http://127.0.0.1:8123/tasks.html |
| 评测工作台 | http://127.0.0.1:8123/workbench.html |
| 评测报告 | http://127.0.0.1:8123/report.html |
| 产品对比 | http://127.0.0.1:8123/compare.html |
| 隔离样例数据 | http://127.0.0.1:8123/sample.html |

> 端口约定：本项目固定 **8123**（本机 8088/18000 被其他系统进程占用）。
> 若通过云桌面访问，直接在桌面 Chrome 打开 `http://127.0.0.1:8123/leaderboard.html` 即可。

### 一键造数并跑通端到端流程

```bash
# 服务保持运行，另开一个终端：
.venv/bin/python scripts/demo.py            # 结果同时打印到 stdout
.venv/bin/python scripts/demo.py 2>&1 | tee scripts/demo-output.txt
```

演示脚本会自动 reseed、合成合格/不合格证据、跑完全部硬约束场景，并把 HTML 报告落盘到 `var/demo-report.html`。
最近一次完整运行结果：**PASS=58 / FAIL=0**（见 `scripts/demo-output.txt`）。

### 运行测试

```bash
.venv/bin/pytest -q
# 79 passed
```

测试使用独立临时目录与临时 SQLite（通过 `EVALBENCH_VAR` / `EVALBENCH_DB` 环境变量隔离），**不会写入或污染 `var/evalbench.db`**。

---

## 2. 功能总览

1. **排行榜**：6 款 MVP 产品，按 4 套锁定权重（企业选型 / 团队采购 / 个人选购 / 产品对标）实时重算；未实测维度显示「待测」，**不按 0 分参与排名**；披露权重覆盖率；支持最多 3 款产品对比。
2. **产品详情**：十维雷达（待测处断线、不与 0 连接）、权重贡献、任务级结果、E0–E4 证据档案、CPST / pass^k、定价 provenance、安全事件与审计。
3. **任务库**：24 个标准化任务、8 大领域、L1–L4 难度；按类别 / 难度 / 状态 / 关键词筛选；点击卡片查看 Rubric 0–4 锚点抽屉。
4. **评测工作台**：选产品与任务 → 建独立运行 → 上传证据（截图 / 录屏 / 导出物，记录 sha256、采集时间、E 级）→ 自动校验 → 按 Rubric 打分；证据等级/形态不足服务端拦截；双人盲评 A/B（隐藏产品名与厂商，审计明细一并脱敏）；分差 > 20、判定不一致或维度差 ≥ 2 自动进仲裁，judge 定稿；保留完整审计时间线。
5. **报告**：自包含 HTML（执行摘要、维度、任务、证据附录、方法与权重、审计声明），页内预览 + 一键打印 / 另存 PDF（含 `@media print`）。
6. **统计口径**：按 scoring-guide 实现 CPST 双口径（含 / 不含返工）与 pass^k 可靠性（`pass^2` 主指标，L3/L4 推荐 `pass^3`，`pass@1` 仅参考）。

---

## 3. 必须遵守的评分与合规口径（硬约束实现位置）

| 约束 | 实现 |
| --- | --- |
| 维度 0–5 与任务 Rubric 0–4 两套量表不可混用 | `app/scoring.py: rubric_q`（0–4，可半档）、`dimension_to_100`（0–5→百分制）；原始分 `score_5` 与归一化 `score_100` 同时落库 `reviews.dimensions` / `runs.final_dimensions` |
| NA ≠ 0 | 无 E3/E4 证据的维度在聚合中直接缺席（`build_corpus._eligible_dimension`），前端显示「待测」；`weighted_total` 对缺失维度不补 0 |
| 排名只对已测维度重归一化并披露覆盖率 | `scoring.weighted_total` 同时给 `formal_total`（原始权重加权和/100）、`renormalized_total`（仅已测维度）、`weight_coverage_pct`；无任何已测维度的产品 `rank=null` 排末尾 |
| 4 套权重是种子配置；`individual_experience` 的 d10=0 但保留展示 | `data/content/dimensions.json` 的 `weight_profiles`；前端权重条与维度表标注「0%（不计权）」，报告/对比仍列出 d10 事实卡并提示 na_rule，**不删除维度、不默认满分**；`product_benchmark` 的 d10=2 |
| 闸门服务端强制 | `scoring.apply_gates` + `services.submit_review`：**G1/G3 失败 task_score=0**（G3 含安全否决 veto）、**G2 封顶 25**、**G4 封顶 50**，并对 `q<50` 做 G4 兜底；自动校验客观失败并入闸门，前端高分不能推翻 |
| 评分必须挂证据包；等级/形态不足拦截 | `services.validate_evidence_pack`：空包 403；低于任务 `min_evidence_level` 403；标称 E3+ 必须含原生导出物，E4 必须含录屏+日志+产物；提交时复核 sha256 |
| 未知自动校验类型显式报错 | `checks.run_check` 抛 `UnknownCheckType` → API 映射 **501** 并写 `auto_check_unknown` 审计，绝不静默跳过；无法自动判定的检查返回 `manual_required`，不默认 pass |
| reference_only 不进榜 | `m365_copilot`、`gemini_workspace` 的 `role=reference_only`，默认不参与排行榜/权重计算，仅在「参照产品」区以事实卡展示 |
| sample-data 物理隔离 + 合成水印 | `var/evalbench_sample.db` 独立库，所有记录 `is_sample=1`；`/api/sample/*` 返回 `is_sample_data=true` 与 `watermark`；主库与真实看板不读取该库 |
| 定价 provenance 展示 | `official / mixed / unverified(media_unverified) / unknown` 随产品与对比/详情展示；媒体价以「媒体价 · 未核实」橙色标记，**不得当官方价** |
| fixtures 用 manifest + SHA256SUMS 校验 | `seed.verify_fixtures` / `GET /api/fixtures/verify`；启动与 demo 均校验 |
| ground_truth 仅评分端 | `GET /api/tasks/{id}/ground-truth` 与 `/api/fixtures/file?path=...ground_truth...` 必须带请求头 `X-Eval-Side: scorer`，否则 403；盲评接口永不返回答案键 |
| pass^k 多次独立运行 | `scoring.pass_k` 只统计 `independent=True` 的独立运行，同会话重试不计入；键名为带尖号的 `pass^2` / `pass^3`；任务 `runs_recommended`（AGT-01/AGT-03/SEC-01/SEC-02 为 3，其余 2） |
| CPST 分母 | 分母为通过 G1–G4 且 q≥60 的独立运行数；失败运行成本计入分子；同时给含返工/不含返工两口径 |

### 分歧与仲裁阈值

- q 分差 **> 20**、A/B 通过判定不一致、任一共同维度 0–5 分差 **≥ 2** → 自动创建 `adjudications(pending)`，运行进入 `adjudication_pending`；
- judge 提交后仲裁单 `resolved` 并以 judge 评分定稿。

---

## 4. 目录结构

```
assist-eval/
├── app/
│   ├── main.py            # FastAPI 路由 + 静态页面挂载 + 异常映射
│   ├── config.py          # 路径/量表/阈值/证据等级与扩展名映射
│   ├── db.py              # SQLite schema、连接、审计写入
│   ├── seed.py            # 内容包导入、sample 隔离库、fixtures 校验
│   ├── scoring.py         # 唯一权威口径：q/闸门/分歧/聚合/权重/CPST/pass^k
│   ├── checks.py          # 自动校验器注册表（未知类型→UnknownCheckType）
│   ├── services.py        # 业务编排：项目/运行/证据/盲评/仲裁/排行榜/报告数据
│   ├── report_render.py   # 自包含 HTML 报告渲染（含打印样式）
│   └── static/
│       ├── css/           # tokens.css（设计令牌）、app.css（组件）
│       ├── js/            # common/leaderboard/product/tasks/workbench/report/compare/sample
│       └── pages/         # 7 个桌面页面
├── data/content/          # 只读内容包（从共享盘复制，源数据未改动）
│   ├── products.json dimensions.json tasks.json scoring-guide.md sample-data.json
│   ├── fixtures/          # manifest.json + SHA256SUMS.txt + 任务夹具 + ground_truth/
│   ├── schemas/ types/
├── scripts/
│   ├── demo.py            # 5 分钟端到端演示（合成证据 + 58 项断言）
│   ├── demo-output.txt    # 最近一次演示记录（PASS=58 FAIL=0）
│   └── DEMO-SCRIPT.md     # 5 分钟口播/操作脚本
├── tests/                 # pytest：评分引擎/校验器/API 全流程（79 用例）
├── var/                   # 运行期数据（SQLite、上传证据、报告；可重建，不入库交付）
├── requirements.txt
└── README.md
```

---

## 5. 主要 HTTP API

元数据：`GET /api/health`、`/api/meta`、`/api/tasks`、`/api/tasks/{id}`、`/api/tasks/{id}/ground-truth`（需 `X-Eval-Side: scorer`）

产品与排行：`GET /api/products`、`/api/products/{id}`、`/api/leaderboard?profile=&project_id=`、`/api/products/{id}/detail?profile=&project_id=`

项目/运行/证据/评分：

- `POST /api/projects`
- `POST /api/runs`、`GET /api/runs?project_id=&product_id=&task_id=`、`GET /api/runs/{id}?blind=true&reviewer_role=A`
- `POST /api/runs/{id}/evidence`（multipart：`file`、`evidence_level=E0..E4`、`collected_at`、`kind`、`note`）
- `POST /api/runs/{id}/auto-checks`
- `POST /api/runs/{id}/reviews?reviewer_id=..&reviewer_role=A|B|judge`
- `POST /api/runs/{id}/cost`
- `GET /api/audit?entity_type=run&entity_id=..`

报告与样例：`GET /api/projects/{pid}/report`、`GET /api/reports/{pid}/html`、`GET /api/sample/leaderboard`、`GET /api/sample/runs`

治理：`GET /api/fixtures/verify`、`POST /api/admin/reseed`

> 评分提交体示例见 `tests/conftest.py: rubric_body()` 与 `scripts/demo.py`。

---

## 6. 测试

```bash
.venv/bin/pytest -q
```

- `tests/test_scoring.py`：Rubric 加权/半档/缺项、双量表换算、四类闸门与兜底、分歧三条件、NA 重归一化/覆盖率/零权重、CPST 双口径、pass^k（含非独立运行排除）。
- `tests/test_checks.py`：各自动校验器、区间/列级公式、PII 列表正则、manual_required 降级、未知类型抛错。
- `tests/test_api_flow.py`：种子计数、reference 隔离、空榜 rank=null、E2/形态不足 403、A/B 共识定稿、分歧仲裁+judge、G3 否决+安全事件、盲评脱敏（含审计明细）、ground_truth 403/200、未知校验 501、审计时间线、报告章节、sample 物理隔离、任务筛选。

---

## 7. 演示与交付

- 5 分钟演示流程（口播 + 点击路径 + 预期现象）：见 [`scripts/DEMO-SCRIPT.md`](scripts/DEMO-SCRIPT.md)。
- 自动化端到端演示与完整断言记录：`scripts/demo.py` / `scripts/demo-output.txt`。
- 最近一次演示报告：运行 demo 后生成 `var/demo-report.html`（也可在「评测报告」页选择演示项目在线打印 PDF）。

## 8. 离线与隐私说明

应用不发起任何网络请求（`url_reachable` 等联网类检查在离线环境自动降级为 `manual_required`，不静默通过）。所有数据保存在本机 `var/`。`data/content/` 为只读种子；`ground_truth/` 仅服务端评分端可见。
