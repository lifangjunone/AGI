# QuizLint

面向教师、教研员和 EdTech 内容团队的「AI 出题 ESLint」：对 JSON / YAML 题库做**确定性质检**，不需要 LLM、不联网、无第三方运行时依赖，CPU 即可运行。

QuizLint 把题库当作代码来 lint：答案键、选项、题干、Bloom 认知层级、无障碍与元数据都变成可配置、可解释的规则；每条 finding 都带**证据**和**修复建议**，并汇总成 0–100 的质量分与静态 HTML 报告。

```text
QuizLint 1.0.0  |  deterministic quiz-bank QA

Bank examples/defective_bank.json
Title Defective demo bank — every rule should fire
Questions 13 (json)   Language en
Score 57.1/100  ████████████████░░░░░░░░░░░░  grade F
Findings 11 error, 17 warning, 4 info  (32 total)   Questions 0/13 clean
```

## 核心特性

- **确定性规则引擎**：30 条规则，覆盖 7 个类别；同一输入永远得到同一结果，可进 CI。
- **可解释**：每条 finding 包含规则 ID、严重级别、问题位置、结构化证据、修复建议。
- **可配置**：规则开关、严重级别、阈值参数、按题号忽略、评分配置均可覆盖。
- **三种报告**：终端彩色报告、机器可读 JSON、单文件 HTML（搜索/筛选/打印，完全离线）。
- **零运行时依赖**：只用 Python 标准库；自带 JSON 与 YAML 解析（内置 YAML 子集解析器，无需 PyYAML）。
- **可验证**：188 个标准库 `unittest` 用例；干净题库 100 分、缺陷题库覆盖全部 30 条规则、修复后回到 100 分。
- **合成 fixture**：干净题库、缺陷题库、修复后题库、YAML 示例题库、示例配置，全部可复现。

## 快速开始（无需安装）

要求 Python 3.9+。在项目根目录直接运行：

```bash
cd quizlint

# 1) 干净题库：0 findings，100 分，退出码 0
python3 -m quizlint lint examples/clean_bank.json

# 2) 缺陷题库：32 findings，57.1 分，默认退出码 1
python3 -m quizlint lint examples/defective_bank.json --fail-on none

# 3) 生成 HTML 报告（可直接用浏览器打开）
python3 -m quizlint lint examples/defective_bank.json \
  --format html -o demo/defective-report.html --fail-on none

# 4) 修复后题库：0 findings，100 分
python3 -m quizlint lint examples/defective_bank.fixed.json
```

默认 `--color auto`：交互终端自动着色，重定向到文件或管道时自动关闭。退出码默认在存在 `error` 时为 1，便于 CI 把关。

## 安装（可选）

```bash
cd quizlint
python3 -m venv .venv
. .venv/bin/activate
pip install -e .
quizlint --version
```

运行时零第三方依赖；构建/可编辑安装只需要 `setuptools`。完全离线机器可预先准备 setuptools，或直接使用 `python3 -m quizlint`（零安装）。仓库中的 `.venv/` 仅用于本地验证，不会进入交付 zip。

## 5 分钟演示：错题 → 报告 → 修复

真实运行记录见 [`demo/demo-transcript.txt`](demo/demo-transcript.txt)，HTML 样例见 [`demo/defective-report.html`](demo/defective-report.html) 与 [`demo/fixed-report.html`](demo/fixed-report.html)。

### 0:00–1:00 先看一条“错题”

`examples/defective_bank.json` 是 13 道题的合成题库，故意注入 30 类问题：

```bash
python3 -m quizlint lint examples/defective_bank.json --color never --fail-on none
```

你会看到：

- 11 个 error、17 个 warning、4 个 info，共 32 条 finding；
- 质量分 **57.1 / 100（F）**；
- 每条 finding 的证据（例如 `answer="E"`、`available_keys="A, B, C, D"`）；
- 每条 finding 的修复建议。

典型问题：

| 题号 | 问题 | QuizLint 的判定 |
| --- | --- | --- |
| DEF-001 | 没有答案键与解析 | QL101 error / QL601 warning |
| DEF-002 | 答案写成 `E`，但只有 A–D；题干双重否定 | QL102 error / QL301 warning |
| DEF-003 | 答案文本 `Paris, Texas` 匹配不到选项；题干含糊量词；alt 只有 "picture" | QL103 / QL302 / QL504 |
| DEF-004 | 单选题给了两个答案；解析说 C 正确；引用“the above” | QL104 / QL602 / QL304 |
| DEF-005 | 答案重复、Bloom 写成 mastery、解析只有 Because. | QL105 / QL402 / QL603 |
| DEF-006 | 选项重复、含 All of the above、id 与上一题重复 | QL201 / QL206 / QL605 |
| DEF-007 | “Paris” 被 “Paris, France” 包含；图片 alt 为空 | QL202 / QL501 |
| DEF-008 | 干扰项离谱、正确项过长、阅读难度过高 | QL203 / QL204 / QL502 / QL503 |
| DEF-009 | 题干要求 evaluate，却标注 remember；年级标 2 | QL401 / QL503 |
| DEF-010 | 缺 id、题干只有两个词、只有两个选项且一个为空 | QL604 / QL303 / QL205 / QL207 |
| 第 12 项 | 整条题被粘成字符串 | QL001 error |
| DEF-012 | 与 DEF-002 题干 87% 相似 | QL607 warning |

### 1:00–2:00 生成报告

```bash
python3 -m quizlint lint examples/defective_bank.json \
  --format html -o demo/defective-report.html --fail-on none
```

HTML 报告是**单文件、无外部资源**：包含分数环、严重级别与类别分布、可搜索/按严重度/类别/规则筛选的 finding 列表、逐题矩阵、规则触发表和评分方法，可直接邮件、归档或浏览器打开。

同时可生成 JSON：

```bash
python3 -m quizlint lint examples/defective_bank.json \
  --format json -o demo/defective-report.json --fail-on none
```

### 2:00–3:00 按建议修复

`examples/defective_bank.fixed.json` 是同一批题目的修复版：

- 补答案与解析；
- 把 `E` 改为 `A`，重写双重否定题干；
- 把答案文本改为选项字母；
- 删除重复选项、空选项、All of the above；
- 补 alt 文本、缩短正确项、简化长难句；
- 修正 Bloom 标签与目标年级；
- 补唯一 id、删除重复/近似重复题。

重新 lint：

```bash
python3 -m quizlint lint examples/defective_bank.fixed.json
```

结果：

```text
Score 100.0/100  grade A
Findings 0 error, 0 warning, 0 info (0 total)
No findings. This bank is ship-ready.
```

### 3:00–5:00 一键复现全部演示

```bash
bash scripts/demo.sh
```

脚本会实际执行测试、规则目录、干净/缺陷/修复/YAML 题库的 lint、JSON/HTML 报告生成，并把完整命令与输出写入 [`demo/demo-transcript.txt`](demo/demo-transcript.txt)。脚本使用 `--fail-on none` 以免“缺陷题库退出码 1”中断演示，但报告中的质量门仍显示 FAIL；末尾另有一步单独验证 CI 退出码为 1。

## 题库格式

支持 `.json`、`.yaml`、`.yml`；未知扩展名会按内容嗅探（`{`/`[` 开头视为 JSON，否则按 YAML）。也支持 `-` 从 stdin 读取。

最小示例：

```json
{
  "title": "Grade 6 Science",
  "language": "en",
  "grade": 6,
  "questions": [
    {
      "id": "SCI-001",
      "type": "single_choice",
      "stem": "Which planet is known as the Red Planet?",
      "options": ["Mars", "Venus", "Jupiter", "Mercury"],
      "answer": "A",
      "explanation": "A is correct because iron oxide dust gives Mars its colour.",
      "bloom": "remember",
      "difficulty": "easy",
      "grade": 6,
      "tags": ["astronomy"]
    }
  ]
}
```

### 字段

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `id` | 建议 | 稳定唯一标识；缺失会产生 QL604，重复会产生 QL605 |
| `type` | 建议 | `single_choice` / `multiple_choice` / `true_false` / `short_answer`；也接受 `mcq`、`multi`、`tf`、`open` 等别名；缺失时按选项和答案推断 |
| `stem` | 是 | 题干；也接受 `question`、`prompt`、`text` |
| `options` | 选择题必填 | 字符串数组，或 `{A: "..."}` 映射，或 `{text, key, image}` 对象数组；也接受 `choices` |
| `answer` | 是 | 见下方“答案键格式”；也接受 `answer_key`、`correct_answer`、`correct` |
| `explanation` | 建议 | 解析；也接受 `rationale`、`solution` |
| `bloom` | 可选 | `remember` / `understand` / `apply` / `analyze` / `evaluate` / `create`，接受 knowledge/comprehension/application/analysis/synthesis/evaluation 别名 |
| `difficulty` | 可选 | 原样保留，仅用于展示 |
| `grade` | 可选 | 目标年级，用于 QL503；也可在题库级设置 `grade` |
| `image` / `images` | 可选 | `{src, alt}` 或字符串；也识别题干/解析/选项中的 Markdown 图片与 `<img>` |
| `tags` | 可选 | 字符串数组 |

### 答案键格式

| 写法 | 含义 |
| --- | --- |
| `"A"` | 选项 A |
| `["A", "C"]` | 多选 A、C |
| `"A, C"` / `"A and C"` | 多选 |
| `1` | 1-based 索引，第一个选项 |
| `0` | 第一个选项（兼容 0-based 数据） |
| `"Mars"` | 精确选项文本（忽略大小写、首尾标点与多余空格） |
| `true` / `"True"` | 判断题，映射到 True 选项 |
| 无选项 + 文本 | 简答题参考答案 |

无法解析时会区分：`missing`（QL101）、`invalid_key` / `unsupported`（QL102）、`text_mismatch`（QL103，并给出最相近选项与相似度）。

### YAML 子集

内置解析器支持题库常用子集：嵌套映射/序列、`- key: value`、流式 `[a, b]` / `{k: v}`、单双引号、`|` 与 `>` 块文本及 `-`/`+` chomping、注释、`---`/`...`。明确不支持锚点/别名、tag、合并键、多文档和块文本缩进指示符，遇到会给出带行号的错误，而不是猜测。示例：[`examples/illustrative_bank.yaml`](examples/illustrative_bank.yaml)。

## CLI 参考

```text
quizlint lint BANK [options]
quizlint rules [--json] [--category CATEGORY]
quizlint config [--config FILE]
quizlint --version
```

`lint` 常用选项：

| 选项 | 说明 |
| --- | --- |
| `-f, --format terminal\|json\|html` | 输出格式，默认 terminal |
| `-o, --output PATH` | 写入文件；HTML 未指定时默认写到题库同目录的 `*.quizlint.html` |
| `-c, --config FILE` | JSON/YAML 配置文件 |
| `--color auto\|always\|never` / `--no-color` | ANSI 颜色；auto 尊重 `NO_COLOR` 和 TTY |
| `--group-by severity\|question` | 终端报告分组方式 |
| `--fail-on error\|warning\|none` | 质量门；默认 error |
| `--disable QL101,QL201` | 临时停用规则 |
| `--severity QL601=error` | 临时覆盖严重级别（error/warning/info/off） |
| `--param QL502.max_grade_level=10` | 临时覆盖阈值参数 |
| `--ignore QL601:DEF-001` | 对指定题忽略规则；省略题号则忽略全部 |
| `--quiet` | 单行摘要（terminal） |
| `--no-evidence` | 终端隐藏证据行 |

退出码：`0` 通过质量门；`1` 命中 `--fail-on` 阈值；`2` 参数/配置/读取/写入错误。JSON 模式下 stdout 只有 JSON，路径等提示写到 stderr。

## 规则库（30 条）

规则按 `QL<类别><序号>` 命名；每条规则都有默认严重度、说明与理由，并在报告中提供证据和修复建议。

| 规则 | 默认严重度 | 类别 | 名称 | 可调参数 |
| --- | --- | --- | --- | --- |
| QL001 | error | structure | Malformed question object | |
| QL101 | error | answer | Missing answer key | |
| QL102 | error | answer | Answer key does not resolve | |
| QL103 | error | answer | Answer text does not match options | |
| QL104 | error | answer | Several keys in a single-choice item | |
| QL105 | warning | answer | Repeated answer key | |
| QL201 | error | options | Duplicate options | |
| QL202 | warning | options | Option contains another option | `min_tokens` |
| QL203 | warning | options | Implausible distractors | `min_stem_content_tokens`, `zero_overlap_share` |
| QL204 | warning | options | Option length cue | `min_ratio`, `min_absolute_gap` |
| QL205 | warning | options | Unusual option count | `min_options`, `max_options` |
| QL206 | info | options | Meta-option present | |
| QL207 | error | options | Empty option | |
| QL301 | warning | stem | Multiple negations in stem | `min_cues` |
| QL302 | info | stem | Vague quantifier | |
| QL303 | warning | stem | Underspecified stem | `max_words` |
| QL304 | warning | stem | Dangling external reference | |
| QL401 | warning | bloom | Bloom level mismatch | `min_gap` |
| QL402 | warning | bloom | Unknown Bloom level | |
| QL501 | error | accessibility | Image without alternative text | |
| QL502 | warning | accessibility | Reading level too high | `max_grade_level`, `min_reading_ease`, `min_words` |
| QL503 | warning | accessibility | Reading level above target grade | `max_gap`, `min_words` |
| QL504 | info | accessibility | Uninformative alt text | `min_alt_chars`, `generic_alts` |
| QL601 | warning | metadata | Missing explanation | |
| QL602 | error | metadata | Explanation cites a different option | |
| QL603 | info | metadata | Explanation too brief | `min_chars` |
| QL604 | warning | metadata | Missing question id | |
| QL605 | error | metadata | Duplicate question id | |
| QL606 | error | metadata | Duplicate stem | |
| QL607 | warning | metadata | Near-duplicate stem | `threshold`, `min_tokens` |

规则设计要点：

- **答案**：先归一化（字母、索引、文本、布尔、列表），再判断缺失、悬空、文本不匹配、单选多答案、重复键。
- **选项**：规范化文本查重；token 连续子串判断“互相包含”；干扰项与题干/答案词汇零重叠比例；正确项长度线索；选项数量；meta-option；空选项。
- **题干**：否定词计数（排除 `not only`）；模糊量词（`many students`、`often`）；无问号/填空/任务动词的超短题干；悬空引用（`according to the above`）。
- **Bloom**：根据祈使任务动词与简短的 `Which/What...` 定义型问句推断认知层级；只有差距 ≥2 才报；低置信度信号不会推翻 apply 级标签。
- **无障碍**：Markdown/HTML/结构化字段中的图片 alt；Flesch-Kincaid 年级与 Reading Ease；目标年级差距；泛化 alt。
- **元数据**：解析缺失/过短/引用错误选项；题号缺失/重复；题干精确与近似重复。

每条规则的完整说明与理由可通过 `python3 -m quizlint rules --json` 读取，报告中也会显示。

## 配置

默认配置内置于规则注册表；JSON/YAML 配置文件只需写覆盖项：

```json
{
  "version": 1,
  "description": "Stricter accessibility policy",
  "scoring": {
    "error": 10,
    "warning": 4,
    "info": 1,
    "budget_per_question": 45
  },
  "rules": {
    "QL502": {
      "severity": "error",
      "params": {"max_grade_level": 10.0, "min_reading_ease": 40.0}
    },
    "QL503": {"enabled": false},
    "QL601": {"severity": "info"},
    "QL204": {"params": {"min_ratio": 1.4}},
    "QL302": {"enabled": false}
  },
  "ignore": [
    {"rule": "QL206", "question": "DEF-005"},
    "QL601:DEF-007"
  ]
}
```

优先级：内置默认值 < `--config` 文件 < CLI 覆盖（`--severity`、`--param`、`--disable`、`--ignore`）。

配置校验是严格的：未知规则 ID、未知参数、非法严重级别、非法评分、错误类型都会以退出码 2 报错，避免“配置写错但静默生效”。用 `python3 -m quizlint config --config examples/quizlint.config.json` 查看完全展开后的生效配置。

`--ignore` 按题号字符串匹配；如果题库存在重复 id，同一 id 的所有题目都会被忽略（QL605 会提示重复 id）。`enabled: false` 等价于 `severity: "off"`。

## 评分与质量门

```text
score = 100 × max(0, 1 − penalty / (questions × budget_per_question))
penalty = Σ severity_weight
默认权重：error = 12, warning = 5, info = 1.5
默认预算：40 分/题
```

- 干净题库：100.0（A）。
- 缺陷示例：32 条 finding → 57.1（F）。
- 等级：A ≥ 90，B ≥ 80，C ≥ 70，D ≥ 60，其余 F。
- 逐题分：`100 − 本题 penalty / 40 × 100`，用于 HTML 逐题矩阵和修复排序。
- 质量门：默认任一 error 退出 1；`--fail-on warning` 把 warning 也视为失败；`--fail-on none` 只出报告不阻断。

分数与门禁是两件事：分数反映整体质量，门禁由 `--fail-on` 决定。被 `--disable` / `--ignore` 抑制的 finding 不参与罚分。

## 报告

### 终端

彩色分数条、按严重度（或按题目）分组的 finding、证据表、修复建议、规则触发表、质量门结论。`--no-color` 或 `NO_COLOR=1` 可关闭颜色；`-o file.txt` 写纯文本。

### JSON

`schema_version`、工具版本、题库信息、分数与公式、摘要、findings（含 `rule_id` / `severity` / `question` / `evidence` / `suggestion`）、逐题、逐规则、完整生效配置。适合入库、二次分析或自建看板。

### HTML

单文件静态报告：不加载外部字体/CSS/JS，不发网络请求；支持搜索、严重度/类别/规则筛选、展开/收起、打印样式；包含分数环、严重度与类别分布、逐题矩阵和评分方法。样例：

- [`demo/defective-report.html`](demo/defective-report.html)
- [`demo/fixed-report.html`](demo/fixed-report.html)
- [`demo/clean-report.html`](demo/clean-report.html)

## 测试与验证

```bash
python3 -m unittest discover -s tests -v
```

覆盖：

- YAML 子集解析与错误定位、JSON/YAML 加载、BOM、stdin、格式嗅探；
- 答案归一化（字母、索引、文本、布尔、多选、异常）、选项对象/映射、图片提取、类型推断、Bloom 别名；
- 30 条规则的触发与“不误报”保护、文本工具、可读性、否定与模糊量词；
- 评分公式、配置合并/校验/文件加载、CLI 参数覆盖；
- 终端/JSON/HTML 报告（ANSI、转义、离线、筛选控件、干净状态）；
- CLI 端到端（退出码、stdin、文件输出、HTML 默认路径、配置错误）；
- fixture 回归：干净题库 100 分、修复题库 100 分、缺陷题库覆盖全部 30 条规则且得分 57.1。

当前结果：**188 tests, OK**。真实终端记录见 [`demo/demo-transcript.txt`](demo/demo-transcript.txt)。

## 项目结构

```text
quizlint/
├── quizlint/
│   ├── cli.py              # 命令行
│   ├── loader.py           # JSON/YAML 加载与格式嗅探
│   ├── yamlish.py          # 零依赖 YAML 子集解析器
│   ├── model.py            # 题库/题目/选项/答案/图片归一化
│   ├── registry.py         # 规则注册表
│   ├── config.py           # 配置合并、校验、CLI 覆盖
│   ├── engine.py           # 规则执行、finding、汇总
│   ├── scoring.py          # 质量分与等级
│   ├── textutil.py         # 文本/可读性/Bloom/否定/相似度
│   ├── rules/              # 30 条规则（按类别分模块）
│   └── report/             # terminal / JSON / HTML
├── tests/                  # 188 个 unittest 用例
├── examples/               # 干净/缺陷/修复/YAML 题库与配置
├── scripts/demo.sh         # 一键演示并记录
├── demo/                   # 运行记录、JSON/HTML 样例
├── pyproject.toml          # 零运行时依赖，console script
└── README.md
```

## 设计说明与边界

- **不做语义判真**：QuizLint 不判断“答案事实上是否正确”，只检查结构、一致性、可测量性与考试学线索。事实校验仍需学科专家或外部知识源。
- **可读性只对英文**：使用 Flesch-Kincaid / Flesch Reading Ease 启发式；非英文题库自动跳过 QL502/QL503。短题干（<20 词 / <15 词）不参与可读性判断，避免小样本失真。
- **Bloom 是启发式**：依据祈使任务动词和简短定义型问句推断；差距 ≥2 才报，低置信度信号不会推翻 apply 标签。它提示复核，不替代教研判断。
- **干扰项与选项线索是启发式**：QL203 在正确答案与题干也没有词汇重叠时会主动跳过，减少误报；QL204 同时要求比例和绝对长度差。
- **alt 只能检查存在性与泛化**：无法验证 alt 是否真正描述了图像；QL504 只识别明显泛化的词。
- **YAML 是明确子集**：遇到锚点、别名、tag、多文档等会报错，不会静默误读。
- **确定性优先**：规则不随机、不调用模型、不访问网络；输出中的时间戳除外，所有 finding/分数均只由输入和配置决定。

## 离线保证

- 运行时依赖：无（Python 标准库）。
- 不调用 LLM/API，不发网络请求。
- 报告为本地静态文件，可断网打开。
- 测试与演示全部本地执行。

## License

代码以 MIT License 发布（见 [`LICENSE`](LICENSE)）；`examples/` 下的合成题库标记为 CC0-1.0。
