# 指定孩子个人高光自动剪辑：市场与端侧方案

日期：2026-12-15。公开产品页和开源 README 调研；没有购买或独立测试商业产品，不给出虚构效果排名。

## 结论

最贴近业务的商业参考是 Trace（PlayerCam + AI Reels）；其次是 Veo/Pixellot 的体育事件与集锦工作流。OpusClip、CapCut、Wisecut 属于通用自动剪辑，不能默认识别少儿比赛中的指定孩子。没有在本轮公开资料中确认“90分钟多人比赛 → 正确认定指定儿童 → 个人高光 → 全程手机/相机离线”的成熟即插即用产品。

不要以“剪辑 Agent”作为唯一技术选型。可靠的个人高光必须分开解决：

1. 谁：本场目标身份和可见性，不能把检测 track ID 当真实身份。
2. 发生什么：球、目标动作、球场区域、比赛事件和声音。
3. 是否值得剪：精彩程度、个人关联度、事件完整性与重复过滤。
4. 怎么交付：片段前后缓冲、顺序、字幕、编码和人工确认。

## 商业产品比较

| 产品 | 公开证据支持的能力 | 对业务的适配 | 本地/端侧结论 |
|---|---|---|---|
| Trace | PlayerCam个人视角、AI Reels个人集锦；官网列足球/篮球/美式足球 | 最值得对标个人儿童体育影像 | 未确认全部AI剪辑可离线运行；不能因有硬件相机就推断推理在设备 |
| Veo Editor | 自动足球事件：进球/射门/角球等；剪辑、标签、下载；可把球员关联事件 | 体育事件工作流强；人工关联球员的步骤值得注意 | 页面要求订阅，未确认手机离线个人高光 |
| Pixellot | 自动体育拍摄、制作、自动集锦，多运动 | 团队体育平台参考 | 未确认个人手机完整离线流程 |
| Hudl Focus | AI跟拍、自动上传Hudl、回放与分析流程 | 拍摄/团队分析成熟业务参考 | 自动上传不等于本地AI个人高光；无此能力保证 |
| OpusClip / ClipAnything | 通用长视频短片、sports类别、reframe、API/MCP | 对标剪辑编排、交付体验 | 网页链接/文件处理；未找到离线部署证据，不适合儿童隐私默认路线 |
| CapCut long-video-to-shorts | 通用长转短产品入口 | 编辑器和导出体验参考 | 本轮页面抓取未建立具体AI功能本地运行证据；不将桌面App等同本地推理 |
| Wisecut / Wish | 长视频候选、自然语言修改、Autopilot和Live Clipping | 剪辑Agent交互参考，非体育个人识别专用 | 官网提供链接/上传与在线工作流，未找到端侧完全离线证据 |

以上是适配度，不是效果实测排序；价格、地区、数据保留与API授权采购前另核。

## 开源路线

- [SoccerNet spotting](https://github.com/SoccerNet/sn-spotting)：明确有500场完整足球广播比赛和17类事件；ball action任务有12类与7场标注比赛。是事件检测基线，不是指定孩子个人身份模型；职业广播到少儿固定机位存在严重域差异，数据许可需审查。
- [PySceneDetect](https://github.com/Breakthrough/PySceneDetect)：镜头切分/边界，帮助避免剪辑跨镜头；不理解精彩程度。
- [Auto-Editor](https://github.com/WyattBlue/auto-editor)：音量/运动等规则剪辑；适合去死时间，不等于个人体育高光。
- [WhisperX](https://github.com/m-bain/whisperX)：本地转写/对齐，辅助解说事件；无解说的儿童比赛收益有限，不能仅凭观众喊声推断进球或归属。
- YOLO小模型 + 体育动作时序模型：端侧检测、候选生成；有限COCO类别不保证小球检测，更不理解投篮是否命中。
- Cutie/SAM2：可辅助目标定位/记忆，不是90分钟身份保证，也不应默认每帧执行重型分割。
- FFmpeg/平台硬件编码：切片、拼接、重编码。导出与模型理解必须分开，不把剪辑工具当高光识别模型。

## 手机、硬件相机、电脑：可行性

推荐 **录制时轻量索引 + 赛后局部精分析 + 硬件编码**。90分钟30FPS约162000帧，2FPS采样仅10800帧；2FPS会漏掉短动作，应对候选窗口增采样，不能以省算力为由把稀疏采样称为完整事件理解。

| 平台 | 推荐负载 | 必须实测的限制 |
|---|---|---|
| 手机 | 硬件解码低分辨率代理、INT8检测/轻量时序、候选确认、硬件编码 | 具体SoC/NPU算子支持、长时温度/耗电/内存、后台限制，不能只看TOPS |
| 相机 | 拍摄时保存target/ball/event sidecar时间索引，简单动作与候选切片 | 相机SoC、开放SDK、NPU和编码器、散热；无接口无法承诺部署 |
| 电脑 | ONNX Runtime/CoreML/DirectML等检测，局部事件模型、FFmpeg导出 | Apple Silicon/Windows实测与模型许可；最适合先做可重复Demo |

若已有机械跟拍系统，录制时写入目标位置/可见性/人工纠错/事件时间戳比赛后重新识别90分钟更可靠。身份不确定的区间排除或请求确认，不能“必须剪出一些”而混入别人。

## 本地 Demo 的边界

### 在线分享版本（2026-12-15）

[打开个人高光候选 Demo](https://lifeyoume.icu/cv-small-models/highlight-web/)。
页面、ONNX 模型和 WASM 运行时由腾讯云提供，视频解码、检测、候选生成和导出在访问者浏览器中运行，没有视频上传接口。无需安装 Python。
流程：选择本地比赛视频 → 在检测画面选择人物 → 先分析短片 → 人工确认候选 → 导出无音频 WebM 或 JSON。
这是运动强度/球接近的候选筛选，不是体育事件识别模型，也不是完整比赛可靠身份跟踪。
建议 Chrome/Edge 桌面浏览器；手机性能和完整90分钟处理尚未验收。

V2效果优化：分区/目标局部放大检测、默认4FPS、上下身HSV外观与位置速度联合关联；
1.5秒短暂丢失恢复、持续歧义时人工重新选人继续。按连续窗口评分并抵消有限背景平移，
增加个人出镜模式和带目标框预览；导出最长边1280px且不放大原片。
基础模型仍为YOLO11n，并未训练体育事件识别或专门儿童ReID。合成测试验证流程和防回归，
真实比赛准确率改善需使用同一授权视频做前后对照，不以功能测试替代精度验收。

`highlight-lab`：本机ONNX YOLO11n（约2.6M参数）+ 稀疏目标关联 + 运动/球接近候选排序 + FFmpeg裁剪拼接。
用户选一个清晰时刻和目标框，扫描出个人关联候选并生成计划JSON、可审查HTML、MP4。仅输出候选，不标注为进球/助攻/抢断。
长时身份、同队交叉、真正体育事件模型、90分钟热稳定性尚未验收。该Demo是电脑本地验证，不是已完成手机/相机部署。

## 建议实施与验收

第一阶段：20分钟授权比赛片段，人工标注目标身份和10–30个真实个人事件，测身份正确率、候选Precision/Recall与边界完整性。随后扩大到完整90分钟。
第二阶段：加入体育时序事件模型与身份人工纠错，支持看候选、删片、调整前后秒数后导出。
第三阶段：具体手机/相机SoC量化与硬件编码，测耗电/热降频/处理总时间和隐私删除机制。
优先同一数据对比Trace/Veo等商业结果（若获授权），不是根据宣传页宣布效果超越。

## 来源与核验

- https://www.traceup.com/ （已读取：PlayerCam、AI Reels、运动类型）
- https://www.veo.co/product/veo-editor （已读取：自动事件、球员关联、下载、订阅）
- https://www.pixellot.tv/ （已读取：体育拍摄、制作、Automatic Highlights）
- https://www.hudl.com/products/focus （已读取：跟拍、上传、回放）
- https://www.opus.pro/ （已读取：ClipAnything、sports、API/MCP）
- https://www.capcut.com/tools/long-video-to-shorts （抓取未提供充分能力证据）
- https://www.wisecut.video/ （已读取：Wish、Autopilot、Live Clipping；未验证实际效果）
- https://github.com/SoccerNet/sn-spotting （已读取）
- https://github.com/Breakthrough/PySceneDetect （已读取）
- https://github.com/WyattBlue/auto-editor （已读取）
- https://github.com/m-bain/whisperX （已读取）
