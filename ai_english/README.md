# AI English · 场景英语练习

使用统计：管理员登录 https://lifeyoume.icu/admin/#heat 查看
“英语学习 · 访问统计”。匿名浏览器UV、页面访问、开始及完成课程，
最近24小时/7天/累计与场景明细。数据从统计上线起记录，不代表跨设备真实人数。

纯静态学习站。正式入口 `index.html`，采用已确认的分步学习设计。
原始资料保留在 `scenes/`；`design-review/index.html` 仍可查看三个设计方案。

## 学习方式

开始一课 → 看懂对话 → 逐句跟读 → 根据中文回忆英文 → 记录完成。
复习入口提供翻答案、自评、再练队列。不提供自动口语评分。
正式学习进度保存在当前浏览器，与设计预览进度分离。

## 英语音频

已接入 MaaS `lym-tts-english`（Tencent CPU VITS LJSpeech）。
每句提供正常/慢速两份 WAV，网页播放固定文件，不使用系统默认朗读。
发布时自动生成缺失音频，哈希缓存保存在 `.publish/audio-cache/`。
生成通过 SSH 调用腾讯云受限脚本，密钥不进入本地或网页。
音频生成失败保留线上旧版本；缓存无需重复生成。

## 新增场景

场景自动分类为吃喝购物、交通出行、住宿、游玩交流、求助与健康。
首页分类显示数量，全部列表按类别分组；搜索始终覆盖所有分类。
分类筛选不做分页，学习返回后保留选择。
默认根据标题规则归类；不确定的进入“其他”。
需要指定分类时，在原 HTML 的 design 注释里添加 `category: stay` 等。
有效 ID：food-shopping、transport、stay、explore、help-health、other。

1. 将场景 HTML 和配图放到 `scenes/`。
2. HTML 沿用当前格式：h1 标题，p.en 英文、p.zh 中文、p.ipa 说明，
   data-element-id="tip" 句型提示。
3. 运行 `node scripts/build-catalog.mjs`。

索引生成前校验标题、对话、译文数量和配图；失败不覆盖旧索引。
生成 `catalog.json` 和离线备用 `catalog-data.js`，无内容变化时不重写。

## 自动更新状态

- 已实现：网站打开时读取最新 JSON；每小时和重新切回页面时检查更新。
- 已实现：提示加载新课程，不自动替换正在学习的场景。
- 已上线：https://lifeyoume.icu/ai-english/
- 已启用：Codex 每小时任务，调用 `node scripts/publish.mjs` 扫描并同步。
- 手动同步：`node scripts/publish.mjs`。无变更跳过，失败保留上一版。
- 定时运行需要本机和 Codex 可用、网络正常；离线时线上继续提供上一版。

完整发布策略见 [UPDATE_STRATEGY.md](UPDATE_STRATEGY.md)。

直接打开 index.html 可使用离线备用索引；也可以本地运行
`python3 -m http.server 8000`。
