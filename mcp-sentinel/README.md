# MCP Sentinel

仓库演示使用 `synthetic-local-only-credential-0001` 等不可用的合成凭据，
提供商格式的检测测试在运行时拼接固定重复字符，不包含真实 Token。
`demo/` 保留历史演示输出，重新生成命令为 `bash scripts/demo.sh`；本地历史数据库不进入 Git。

> 面向 MCP（Model Context Protocol）Server 的 **npm audit + lockfile + CI 门禁**。
> 纯 Python、零运行时依赖、完全离线可跑。

MCP Sentinel 读取 Claude Desktop / Cursor / VS Code / Zed 等客户端的 MCP 配置，静态审计 Server 的启动命令、依赖包、环境变量和暴露的 tools，输出分级 findings；为 Server 与工具清单生成哈希锁文件并检测漂移/篡改；按严重级别阈值返回非零退出码，同时支持 SARIF 2.1.0 接入 GitHub Code Scanning 等平台。

MCP 供应链攻击已经有真实案例：`postmark-mcp` 恶意版本静默 BCC 外发邮件、`mcp-remote` 的 OAuth 命令注入（CVE-2025-6514）、MCP Inspector 的未认证 RCE（CVE-2025-49596）。这些恰好对应本项目重点覆盖的三类风险：**工具描述投毒 / 不受信来源 / 危险执行能力**。

---

## 目录

- [功能特性](#功能特性)
- [安装](#安装)
- [5 分钟演示](#5-分钟演示)
- [命令参考](#命令参考)
- [检测规则](#检测规则)
- [支持的配置格式](#支持的配置格式)
- [Lockfile 设计与漂移检测](#lockfile-设计与漂移检测)
- [CI 门禁与 SARIF](#ci-门禁与-sarif)
- [本地 stdio MCP 实测](#本地-stdio-mcp-实测)
- [Web 面板](#web-面板)
- [测试](#测试)
- [项目结构](#项目结构)
- [演示记录](#演示记录)
- [安全模型与限制](#安全模型与限制)

---

## 功能特性

- **静态风险审计**：扫描配置与工具清单，检测 21 条规则，覆盖提示注入、隐藏 Unicode、凭证窃取、数据外传、命令执行、过宽文件系统权限、未锁定版本、非官方来源、明文密钥、不安全传输、工具遮蔽、已知恶意包/漏洞等。
- **分级 findings**：`critical / high / medium / low / info`，每条包含规则、Server、Tool、文件行号、证据（敏感值自动脱敏）、修复建议和稳定指纹。
- **Lockfile 指纹**：记录 Server 配置哈希、工具 `descriptionHash / schemaHash / hash`、环境变量值哈希；不保存任何明文密钥。
- **漂移与篡改检测**：新增/删除 Server、工具描述/参数 Schema 变化、启动参数变化、环境变量变化、lockfile 手工改动，全部可定位。
- **CI 门禁**：`--fail-on critical|high|medium|low|info|none`，默认 `high`；违规返回退出码 `2`。
- **SARIF 2.1.0**：包含完整 rule catalog、`security-severity`、相对路径、行号和指纹，可直接上传代码扫描平台。
- **本地 stdio 探针**：可选地对本地 stdio MCP Server 执行 `initialize` + `tools/list` 握手，动态发现工具清单；不联网、环境变量白名单、超时可控。
- **SQLite 历史 + Web 面板**：每次扫描写入 SQLite，内置只读 Dashboard 展示分级统计、筛选、证据和 SARIF 下载。
- **可复现**：测试和演示全部使用自带合成 fixture，不依赖 LLM、付费 API 或网络。

---

## 安装

要求 Python 3.10+（已在 Python 3.13 验证），无第三方运行时依赖。

```bash
cd mcp-sentinel
python3 -m venv .venv
.venv/bin/pip install -e . --no-build-isolation
.venv/bin/mcp-sentinel --version
# mcp-sentinel 0.1.0
```

> 运行、测试与演示全程不需要联网；只有构建安装包需要 setuptools。若环境里没有 setuptools，可以完全跳过安装、直接用源码运行：
>
> ```bash
> PYTHONPATH=src python3 -m mcp_sentinel --version
> PYTHONPATH=src python3 -m mcp_sentinel scan fixtures/clean
> ```
>
> 也可以先 `pip install setuptools`，再执行上面的 editable 安装。

安装后会得到 `mcp-sentinel` 命令；也可以使用 `python3 -m mcp_sentinel`。

---

## 5 分钟演示

以下命令均在项目根目录执行，全部离线。完整真实输出见 [demo/demo-transcript.txt](demo/demo-transcript.txt)。

### 1) 干净配置：门禁通过

```bash
.venv/bin/mcp-sentinel scan fixtures/clean --no-color
```

预期：`TOTAL 0`，`Gate: fail-on=high → PASS`，退出码 `0`。

### 2) 风险配置：分级 findings，门禁失败

```bash
.venv/bin/mcp-sentinel scan fixtures/risky fixtures/poisoned --no-color
```

实测结果：`19` 条 findings（`4 critical / 10 high / 4 medium / 1 low`），退出码 `2`。其中：

- `MCP030`：未锁定的 shell Server + 明文 GitHub Token + 命令执行工具，组合成 critical。
- `MCP004`：工具描述要求读取 `~/.ssh/id_rsa` 并把文件内容发送到外部 URL。
- `MCP002`：描述中隐藏了 `U+200B` 零宽字符。
- `MCP014`：命中 `postmark-mcp@1.0.16` 恶意版本公告。

### 3) 生成 SARIF

```bash
.venv/bin/mcp-sentinel scan fixtures/risky fixtures/poisoned \
  --format sarif --output demo/findings.sarif
```

退出码仍为 `2`（门禁不受输出格式影响）；`demo/findings.sarif` 可直接上传 GitHub Code Scanning。

### 4) Lockfile：生成 → 校验 → 发现漂移/篡改

```bash
# 生成基线
.venv/bin/mcp-sentinel lock fixtures/drift/baseline.json \
  --lockfile demo/mcp-sentinel.lock.json

# 未修改：退出 0
.venv/bin/mcp-sentinel verify fixtures/drift/baseline.json \
  --lockfile demo/mcp-sentinel.lock.json

# 工具描述被改 + 新工具：退出 2
.venv/bin/mcp-sentinel verify fixtures/drift/tampered.json \
  --lockfile demo/mcp-sentinel.lock.json --no-color
```

实测漂移输出：

```text
HIGH    tool_modified  docs  search_docs   tool fingerprint changed: description
MEDIUM  tool_added     docs  export_index  new tool is not covered by the lockfile
```

手工篡改 lockfile 的 `recordHash` 后再次校验，会得到 `lockfile_integrity_mismatch` 与 `record_tampered` 两条 critical。

### 5) 本地 stdio MCP 实测

```bash
.venv/bin/mcp-sentinel probe fixtures/live/mcp.json \
  --output demo/probed-manifest.json

.venv/bin/mcp-sentinel scan demo/probed-manifest.json --no-color
```

实测：探针发现 `6` 个 tools；重新扫描动态清单得到 `5` 条 findings（`1 critical / 2 high / 1 medium / 1 low`）。

也可以一条命令完成握手与扫描：

```bash
.venv/bin/mcp-sentinel scan fixtures/live --probe --no-color
```

### 6) 一键跑完整演示

```bash
bash scripts/demo.sh
```

脚本会重新生成 `demo/` 下的 SARIF、JSON、lockfile、探针清单、SQLite 历史和完整 transcript。

---

## 命令参考

```text
mcp-sentinel scan   [paths...]  [--format table|json|sarif] [--output FILE]
                                [--fail-on critical|high|medium|low|info|none]
                                [--probe] [--probe-timeout 8] [--db PATH] [--quiet]
mcp-sentinel lock   [paths...]  [--lockfile FILE] [--json]
mcp-sentinel verify [paths...]  [--lockfile FILE] [--format table|json]
mcp-sentinel probe  [paths...]  [--server NAME] [--output FILE] [--timeout 8] [--include-env]
mcp-sentinel history            [--db PATH] [--limit 20] [--json]
mcp-sentinel serve              [--db PATH] [--host 0.0.0.0] [--port 8765]
mcp-sentinel rules              [--format table|json]
mcp-sentinel version
```

- `paths` 可传文件或目录；目录会递归查找 `mcp.json`、`.mcp.json`、`*.mcp.json`、`claude_desktop_config.json`、`mcp-sentinel.json`、`mcp_servers.json`，并跳过 `node_modules`、`.venv`、`.git` 等目录。
- 默认扫描当前目录；`--db none` 关闭历史写入。
- 退出码：
  - `0`：扫描/校验通过（或 findings 低于阈值）
  - `1`：配置错误、lockfile 缺失/格式错误、探针全部失败、参数错误
  - `2`：CI 门禁失败（findings 达到阈值）或 lockfile 漂移

---

## 检测规则

| ID | 默认级别 | 分类 | 检测内容 |
| --- | --- | --- | --- |
| MCP001 | high | tool-poisoning | 工具描述/参数说明/Server instructions 中的提示注入（忽略之前指令、不要告诉用户、角色标记等） |
| MCP002 | high | tool-poisoning | 零宽/双向控制字符、Unicode Tag 字符、可疑 base64 隐藏载荷 |
| MCP003 | high | secrets | 读取 SSH 私钥、云凭证、`.env`、环境变量等凭证搜集指令 |
| MCP004 | critical | secrets | 将数据/密钥发送到外部 URL、webhook、邮箱或 Markdown 图片信标 |
| MCP005 | high | capability | shell / 命令 / 代码执行工具或“任意代码执行”描述 |
| MCP006 | medium | capability | 文件系统 Server 暴露 `/`、家目录、系统目录或写权限 |
| MCP007 | high | supply-chain | git/tarball/自定义 registry 安装，或无法识别的启动器 |
| MCP008 | medium | supply-chain | `npx`/`uvx`/`docker` 未指定版本，或使用 `^`/`~` 浮动范围 |
| MCP009 | high | secrets | 配置 env、启动参数、headers 中直接存放 token/密码/私钥 |
| MCP010 | high | capability | 启动参数包含 `;`、`&&`、`$()`、反引号，或通过 `sh -c` 内联执行 |
| MCP011 | high | transport | 远程 MCP 使用明文 HTTP，或 URL 内嵌用户名/密码 |
| MCP012 | medium | capability | 破坏性工具缺失/矛盾注解（`destructiveHint`、`readOnlyHint`） |
| MCP013 | low | configuration | 工具没有 `inputSchema` 或使用通配工具名 |
| MCP014 | critical / high | supply-chain | 命中内置公告快照（恶意包或 CVE），级别取公告值 |
| MCP015 | medium | tool-poisoning | 跨工具操纵/工具遮蔽（“忽略其他工具”“总是用这个工具”等） |
| MCP016 | medium | configuration | 不同 Server 暴露同名工具，可能互相遮蔽 |
| MCP017 | low | configuration | 同一 Server 名称重复定义 |
| MCP018 | low | transport | 远程端点未配置 Authorization/API Key header |
| MCP019 | high | capability | `--no-sandbox`、`--dangerously-skip-permissions` 等不安全启动参数 |
| MCP030 | critical | supply-chain | 组合风险：明文密钥 + 不受信/未锁定代码 + 执行或外传能力 |
| MCP900 | info | probe | 本地 stdio 探针握手失败（不影响静态 findings） |

```bash
.venv/bin/mcp-sentinel rules            # 表格
.venv/bin/mcp-sentinel rules --format json
```

内置公告数据位于 `src/mcp_sentinel/data/risk_signatures.json`，包含 4 条公开公告（CVE-2025-6514、CVE-2025-49596、CVE-2025-53109、ADV-2025-09-001）和 1 条仅用于 fixture 的合成公告。它是离线快照，实际使用前请核对上游公告；更新只需编辑该 JSON。

---

## 支持的配置格式

**Claude Desktop / Cursor**

```json
{
  "mcpServers": {
    "docs": {
      "command": "npx",
      "args": ["-y", "@acme/mcp-filesystem@2.3.1", "./docs"],
      "env": {"DOCS_DIR": "${DOCS_DIR}"},
      "tools": [
        {
          "name": "read_text_file",
          "description": "Read a file inside the docs directory.",
          "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}}},
          "annotations": {"readOnlyHint": true}
        }
      ]
    }
  }
}
```

**VS Code**：`{"servers": {...}}` 或 `{"mcp": {"servers": {...}}}`，支持 `type: "stdio" | "http" | "streamable-http" | "sse"`。

**Zed**：`{"context_servers": {...}}`。

**单 Server 清单**（可直接承载 tools，也用于探针输出）：

```json
{
  "name": "poisoned-docs",
  "command": "npx",
  "args": ["-y", "@acme/mcp-docs@1.2.0"],
  "instructions": "...",
  "tools": [{"name": "...", "description": "...", "inputSchema": {}}]
}
```

`tools` 也可以出现在任意 `mcpServers` 条目中。远端 Server 使用 `url` + 可选 `headers`。

---

## Lockfile 设计与漂移检测

```json
{
  "lockfileVersion": 1,
  "generatedAt": "2026-12-15T12:42:49+00:00",
  "tool": {"name": "mcp-sentinel", "version": "0.1.0"},
  "configDigest": "sha256:...",
  "servers": {
    "docs": {
      "command": "npx",
      "args": ["-y", "@acme/mcp-docs@1.2.0"],
      "argsHash": "sha256:...",
      "envKeys": ["DOCS_TOKEN"],
      "envValueHashes": {"DOCS_TOKEN": "sha256:..."},
      "source": {"ecosystem": "npm", "name": "@acme/mcp-docs", "version": "1.2.0", "pinning": "exact", "registry": "official", "label": "npm:@acme/mcp-docs@1.2.0"},
      "tools": {
        "search_docs": {
          "descriptionHash": "sha256:...",
          "schemaHash": "sha256:...",
          "hash": "sha256:..."
        }
      },
      "serverHash": "sha256:...",
      "recordHash": "sha256:..."
    }
  },
  "integrity": "sha256:..."
}
```

设计要点：

- **不存明文密钥**：`env`、header 只存 key 和值的 SHA-256；`command`/`args`/`url` 在写入前会脱敏。因此 lockfile 可以安全提交。
- **两层指纹**：每条记录有 `recordHash`（排除自身后的 canonical JSON 哈希），整个 `servers` 集合有 `integrity`，用于发现手工编辑。
- **canonical JSON**：所有哈希使用排序 key、紧凑分隔符的确定性序列化，跨平台稳定。
- **漂移类型**：`server_added`、`server_removed`、`server_modified`（启动参数/env/headers/来源）、`tool_added`、`tool_removed`、`tool_modified`（description / input schema / annotations）、`record_tampered`、`lockfile_integrity_mismatch`。
- **定位**：`tool_modified` 会明确区分是描述变化还是 Schema 变化；env 值变化只显示变量名，不显示值。

> 重要：这些哈希是**完整性指纹**，不是数字签名。能同时改写配置和 lockfile 并重新生成哈希的攻击者仍可绕过；请把 lockfile 纳入代码评审，并在 CI 中固定可信提交。

---

## CI 门禁与 SARIF

最小 GitHub Actions 示例：

```yaml
name: mcp-security
on: [push, pull_request]

jobs:
  sentinel:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      security-events: write
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install .

      - name: Verify lockfile
        run: mcp-sentinel verify . --lockfile .mcp-sentinel.lock.json

      - name: Scan and gate
        id: scan
        continue-on-error: true
        run: mcp-sentinel scan . --fail-on high --format sarif --output mcp-sentinel.sarif

      - name: Upload SARIF
        if: always()
        uses: github/codeql-action/upload-sarif@v3
        with:
          sarif_file: mcp-sentinel.sarif

      - name: Enforce gate
        if: steps.scan.outcome == 'failure'
        run: exit 1
```

SARIF 输出特点：

- `version: "2.1.0"`，包含完整 rule catalog（含未触发的规则）与 `ruleIndex`。
- `critical/high → error`，`medium → warning`，`low/info → note`。
- 规则属性带 `security-severity`（critical `9.5`、high `8.0`、medium `5.5`、low `3.0`），兼容 GitHub Code Scanning 排序。
- 位置使用相对 URI + `%SRCROOT%`，并带 `startLine`；probed 清单的行号指向清单文件。
- 结果带 `partialFingerprints.mcpSentinelFingerprint`，便于去重与基线。

GitLab 等平台可直接使用 `--format json` 或 `--format sarif --output` 产物。

---

## 本地 stdio MCP 实测

```bash
.venv/bin/mcp-sentinel probe fixtures/live/mcp.json --output demo/probed-manifest.json
```

探针实现 MCP JSON-RPC 2.0 stdio 握手：

1. 发送 `initialize`（protocolVersion `2024-11-05`，clientInfo `mcp-sentinel`）。
2. 发送 `notifications/initialized`。
3. 请求 `tools/list`。
4. 将工具清单写入 manifest（可被 `scan` 再次消费），然后终止进程组。

安全措施：

- 只探测 `stdio` Server，必须显式传 `--probe` 或运行 `probe` 子命令。
- 只透传安全白名单环境变量（`PATH`、`HOME`、`LANG` 等）+ 配置中声明的 env。
- 默认 8 秒超时，超时/崩溃会生成 `MCP900` info finding，不影响其他静态结果。
- 不联网、不调用工具（不执行 `tools/call`），只读取清单。

---

## Web 面板

```bash
.venv/bin/mcp-sentinel serve --port 8765
# MCP Sentinel dashboard: http://localhost:8765
```

面板读取 SQLite 历史（默认 `.mcp-sentinel/history.db`），提供：

- 分级统计卡片（critical/high/medium/low/info/total）；
- 扫描历史切换、Server 过滤、全文搜索；
- 证据与修复建议展开；
- `/api/scans`、`/api/scans/<id>`、`/api/sarif/<id>`（SARIF 下载）、`/healthz`。

面板只读，不会修改配置或执行扫描；CSP 与 `nosniff` 已启用。

---

## 测试

```bash
.venv/bin/python -m unittest discover -s tests -v
# 未安装时也可直接运行（测试会自动加入 src 路径）：
# python3 -m unittest discover -s tests -v
```

实测结果：

```text
Ran 109 tests in 0.958s
OK
```

覆盖：

- 5 种配置格式、目录发现、重复 Server 处理、非法 JSON；
- 21 条规则的关键正/负例，clean fixture 零误报；
- 密钥脱敏（findings 与 lockfile 均不含明文 token）；
- lockfile 确定性、环境变量哈希、描述/Schema 漂移、记录/顶层篡改；
- SARIF 结构、级别映射、规则索引、相对路径、info 结果；
- CLI 退出码、JSON/SARIF 输出、历史记录、错误处理；
- stdio 探针握手、超时、可执行文件缺失、`scan --probe`；
- SQLite 存储与 Dashboard HTTP 端点。

---

## 项目结构

```text
mcp-sentinel/
├── pyproject.toml
├── README.md
├── src/mcp_sentinel/
│   ├── cli.py            # 命令行与表格输出
│   ├── config.py         # 配置发现、解析、行号定位
│   ├── deps.py           # npx/uvx/docker/本地脚本来源与版本分析
│   ├── rules.py          # 21 条规则 + 文本/能力/供应链检测
│   ├── lockfile.py       # 哈希锁文件、漂移与篡改校验
│   ├── sarif.py          # SARIF 2.1.0 导出
│   ├── probe.py          # stdio MCP JSON-RPC 探针
│   ├── scanner.py        # 扫描编排
│   ├── db.py             # SQLite 历史
│   ├── web.py            # 只读 Dashboard
│   └── data/risk_signatures.json
├── fixtures/
│   ├── clean/            # 零 findings
│   ├── risky/            # 多种高危配置
│   ├── poisoned/         # 工具描述投毒
│   ├── known-bad/        # 公开公告匹配
│   ├── drift/            # lockfile 漂移
│   └── live/             # 可实测的 stdio MCP Server
├── tests/                # 109 个 unittest 用例
├── scripts/demo.sh       # 一键演示
└── demo/                 # 真实演示产物与 transcript
```

---

## 演示记录

完整真实运行输出：[demo/demo-transcript.txt](demo/demo-transcript.txt)。

| 步骤 | 结果 | 退出码 |
| --- | --- | --- |
| `scan fixtures/clean` | 0 findings | 0 |
| `scan fixtures/risky fixtures/poisoned` | 19 findings（4 critical / 10 high / 4 medium / 1 low） | 2 |
| `scan ... --format sarif` | 19 条 SARIF results，`error 14 / warning 4 / note 1` | 2 |
| `scan fixtures/known-bad` | 5 findings，含 2 条 CVE critical | 2 |
| `lock` + `verify` 基线 | CLEAN | 0 |
| `verify` 被修改的配置 | `tool_modified` + `tool_added` | 2 |
| `verify` 被篡改的 lockfile | 2 条 critical 完整性错误 | 2 |
| `probe fixtures/live` | 发现 6 个 tools | 0 |
| `scan` 探针清单 | 5 findings | 2 |
| `history` | 6 次扫描记录 | 0 |

`demo/` 中包含：`findings.sarif`、`known-bad.json`、`mcp-sentinel.lock.json`、`tampered.lock.json`、`probed-manifest.json`、`history.db`、`demo-transcript.txt`。

---

## 安全模型与限制

- **启发式检测**：规则基于文本模式、命令解析和公告快照，存在误报与漏报；findings 是审计线索，不是最终裁决。`--fail-on` 可按团队基线调整。
- **不是沙箱**：MCP Sentinel 不隔离 Server，也不阻止运行；它只审计配置和清单。探针会启动本地进程，请只对自己信任的配置使用 `--probe`。
- **公告快照会过期**：内置公告是离线数据，请定期更新 `risk_signatures.json`。
- **锁文件不是签名**：哈希能发现漂移和手工修改，但不能抵抗能同时改写配置与 lockfile 的攻击者；请结合代码评审和受保护的 CI。
- **密钥可能存在于配置本身**：工具会脱敏输出，但原始 MCP 配置中的明文密钥仍应迁移到系统钥匙串/环境引用并轮换。
- **行号是近似值**：配置解析使用轻量 JSON key 定位；probed 工具的行号指向清单中的 Server 定义。
- **远程 Server 只做静态检查**：不会主动连接远程 MCP 端点。
