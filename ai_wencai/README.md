# 出口成章 · 聊天里的诗词典故

纯静态学习站，参考 `ai_english` 的模式：内容与页面分离，构建脚本校验后生成索引。
目标不是写作，而是让诗词典故在日常对话里**张口就来**：用得准、接得巧、不掉书袋。

## 栏目
- **古人趣事**：每则注明出处与可信度（正史 / 笔记逸事 / 民间传说），拆解"好笑在哪""能学到的招"。
- **话题弹药库**：按安慰、劝勉、赞美、自嘲、救场等场景分类；每句含原文、出处、意思、适用场合、别这么用、示范。
- **接话练习**：开放题（先自己说，再看示范与反面教材）和选择题。
- **复习**：优先抽查标记为"还不会用"的名句。

进度保存在当前浏览器（localStorage `wencai-progress-v1`），无需登录。

## 新增内容（沉淀流程）
跟「妙笔生花 · 文采口才私教」学完后，把内容按下面格式写入 `content/`，再构建：

1. `content/stories/<id>.json`：必填 id、title、credibility、source、paragraphs、skill{name,body}；
   可选 people、quote、whyFunny、phrases（名句 id）、drill（练习 id）。
2. `content/phrases/<分类>.json`（数组）：必填 id、text、source、meaning、scene、category；可选 avoid、example、tip、note。
3. `content/drills/<id>.json`：type 为 `open`（需 demos）或 `choice`（choices 中必须恰好一个 best）。
4. 运行 `node scripts/build-catalog.mjs`。

分类 ID：comfort 安慰、encourage 劝勉、praise 赞美、selfmock 自嘲、rescue 救场、toast 祝酒、
farewell 送别重逢、homesick 思乡、time 时间光阴、scenery 看风景、life 谈人生、refuse 得体拒绝。

构建会校验必填字段、id 唯一、分类有效、交叉引用存在、选择题唯一最佳答案；失败不覆盖旧索引，
内容无变化时不重写。

## 准确性原则
诗文必须准确并注明出处；拿不准的不收录。传说类故事必须标注"正史无载"。

## 本地预览
直接打开 `index.html`（使用离线索引 `catalog-data.js`），或运行 `python3 -m http.server 8000`。

## 上线
已上线：https://lifeyoume.icu/ai-wencai/ 。发布版本、验证记录与回滚说明见
[部署记录](../deployments/services/ai-wencai.md)。
