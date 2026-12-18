# CV 小模型调研报告

调研时间：2026-11-20\
项目目录：`/Users/bytedance/Desktop/agi/cv-small-model-radar`

## 1. 先给结论

“CV 小模型”不要按一个排行榜选，要按任务拆：

| 场景 | 首选方向 | 推荐优先级 |
| --- | --- | --- |
| 实时检测、分割、姿态、OBB | YOLO11n/s + 必要时 SAM/SAM2 | 高 |
| OCR、票据、PDF、文档结构化 | PaddleOCR / PaddleOCR-VL | 高 |
| 图文检索、以图搜图、零样本分类 | MobileCLIP / SigLIP / CLIP 系列 | 高 |
| 多任务本地视觉 foundation model | Florence-2-base/base-ft | 中高 |
| 本地轻量“看图聊天” | SmolVLM-500M、Qwen2.5-VL-3B | 中高 |
| 云端“看图 + 推理 + 结构化输出” | Gemini Flash/Lite、Claude Haiku、OpenAI mini/低成本视觉模型、Qwen-VL API | 高 |
| 人体 3D / Human Mesh Recovery | InstantHMR；SAM 3D Body / Dataset | 中高，但仅限人体 3D 专项 |
| 多人场景下找指定人 | CUHK-SYSU / PRW 做 Person Search；Market-1501 / MSMT17 做 ReID；MOT17/MOT20 做多人检测跟踪前置 | 高，但大多是学术数据 |

我的建议是：如果你要开产品原型，先用 **API 轻量视觉模型**把功能跑通；如果用量起来或数据敏感，再把高频子任务拆成本地小模型，例如 OCR 用 PaddleOCR、检测用 YOLO、检索用 MobileCLIP。

如果你的目标是“多人画面里识别某一个人”，不要直接拿通用 CV/VLM 数据集训练。这里至少有三种不同问题：

- **Person Search**：输入一张目标人 query，再从多人场景图里检测并找出这个人。最贴近“多人场景下的单人物识别”。
- **Person ReID**：已经有人体框/crop，判断跨摄像头、跨帧是不是同一个人。它适合做 embedding / 特征模型，但默认不负责从整图里找人。
- **MOT / Crowd Tracking**：视频里把每个人检测、跟踪、分配 track id。它适合训练/评估检测跟踪前置模块，但身份 ID 通常只在同一视频序列内成立，不能当跨场景 ReID 标签。

## 2. 分类框架

### A. 平台 API 轻量视觉模型

适合：

- 快速上线，不想维护 GPU；
- 需要“看图 + 语言推理 + JSON 输出”；
- 图片/视频/PDF 的输入形态复杂；
- 业务还在探索，需求经常变。

短板：

- 单次成本和并发受平台限制；
- 隐私、数据驻留、稳定性需要评估；
- 对检测框、OCR 字符级准确率、分割 mask 的控制通常不如专用模型。

### B. 本地/端侧小模型

适合：

- 高频、低延迟、规模化推理；
- 数据不能出域；
- 任务固定，例如检测、OCR、分类、Embedding；
- 需要可微调、可蒸馏、可量化。

短板：

- 需要工程维护；
- 通用推理弱于大模型 API；
- 需要自己做评测、监控和版本管理。

## 3. 平台与模型调研

### OpenAI

定位：通用多模态 API，适合把图片理解、视觉问答、结构化抽取和工具调用串起来。

本轮只把 OpenAI 放入“平台 API 候选”，不强行写死具体小模型名。原因是官方模型页动态变化明显，实施时应以当前账号可见模型、价格页和 OpenAI Docs 为准。

适合：

- 图片内容理解；
- 截图/界面理解；
- 简单视觉 QA；
- 需要和 agent/tool calling 结合的产品原型。

不适合单独承担：

- 高精度目标检测；
- 大规模 OCR；
- 像素级分割。

### Google Gemini

Gemini API 模型页明确展示 Flash、Flash-Lite、Pro 等多模态模型线，模型支持文本、图像、音频、视频、PDF 等模态。对于 CV 小模型调研，重点看 Flash / Flash-Lite 这一层。

适合：

- 多模态输入复杂，尤其视频/PDF；
- 想用低延迟模型做视觉理解；
- 需要快速 API 原型。

注意：

- Gemini 具体模型命名、区域、Vertex/AI Studio 可用性变化较快；
- 如果要做生产报价，需要单独核价格、速率限制和数据策略。

### Anthropic Claude

Claude 当前模型概览中说明 current lineup 支持 image input、vision 和 tool use；Haiku 线定位为高吞吐、低延迟任务，例如 classification、extraction、routing。

适合：

- 图像理解后的分类、抽取、路由；
- 需要更稳的长上下文解释；
- 文档截图、表单截图、客服/审核类视觉输入。

不适合：

- 直接替代 YOLO/PaddleOCR/SAM 这类专用 CV 引擎；
- 对框/点/mask 有强指标约束的任务。

### Alibaba Qwen

Qwen2.5-VL-3B-Instruct 是本轮最值得重点关注的开源小 VLM 之一。公开模型卡显示它面向视觉识别、文本/图表/布局理解、视觉定位、结构化输出、视频理解等能力，并提供 3B / 7B / 72B 系列。

推荐用法：

- 本地或私有化验证小 VLM 能力；
- 文档图像、图表、UI 截图理解；
- JSON 坐标/属性输出；
- 作为 API 模型之外的成本优化候选。

风险：

- `qwen-research` 许可需要结合你的商业场景确认；
- 3B 虽小，但仍不是手机级轻模型；
- 实际 OCR 和 JSON 稳定性要用业务样本测。

### Hugging Face SmolVLM

SmolVLM-500M-Instruct 是典型“真的小”的 VLM。模型卡写明它面向效率，可回答图像问题、描述视觉内容、转录文本，并提到单图推理约 1.23GB GPU RAM。

适合：

- 端侧/边缘实验；
- 低成本图片描述、简单 VQA；
- 隐私敏感但任务不复杂的场景。

风险：

- 英文能力更明确；
- 复杂文档、表格、推理不应期待过高。

### Microsoft Florence-2

Florence-2-base 只有 0.23B，large 也只有 0.77B。它不是聊天式 VLM，而是 prompt-based 多任务视觉模型，可以做 caption、detection、segmentation、phrase grounding 等任务。

适合：

- 本地多任务 CV baseline；
- 需要一个模型覆盖 caption/detection/grounding；
- 不想一开始就维护多个专用模型。

风险：

- 常见用法依赖 `trust_remote_code=True`；
- 输出需要按任务做后处理；
- 对话式复杂推理不如 VLM API。

### Ultralytics YOLO11

YOLO11 是本轮检测类首选。官方文档说明它覆盖 detection、segmentation、classification、pose、oriented bounding boxes，并提供 `yolo11n/s/m/l/x` 等变体。文档还提到 YOLO11m 在 COCO 上相比 YOLOv8m 使用更少参数并取得更好 mAP。

适合：

- 实时目标检测；
- 生产部署；
- 端侧/边缘/云都可能覆盖；
- 需要训练、验证、导出全工具链。

风险：

- 商业许可证要确认；
- 它是专用检测/分割模型，不是通用视觉推理模型。

### PaddleOCR / PaddleOCR-VL

PaddleOCR 是 OCR 和文档解析方向最值得直接试的工程栈。公开 README 强调支持 PDF/图片到 Markdown/JSON 的结构化输出，PaddleOCR-VL-1.6 是 0.9B 文档 VLM，PP-OCRv6 有 tiny/small/medium 三档，并写明 1.5M / 7.7M / 34.5M 参数层级。

适合：

- OCR；
- 票据/表格/合同/PDF 解析；
- RAG 前处理；
- 多语言文档场景；
- 需要本地和服务化部署。

风险：

- Paddle 生态和 PyTorch 主栈可能有集成成本；
- 文档解析和通用图像理解要分开评估。

### Apple MobileCLIP

MobileCLIP-S0 是很好的图文 embedding / 零样本分类小模型候选。模型卡显示 S0 的图像和文本侧参数量分别约 11.4M 和 42.4M，并声称相近 zero-shot 性能下比 OpenAI ViT-B/16 更快、更小。

适合：

- 以图搜图；
- 图文检索；
- 端侧分类；
- 相似图片聚类；
- 内容粗筛。

风险：

- 不是检测/OCR/VQA；
- Apple AMLR 许可需审。

### Meta SAM / SAM2

SAM 适合 promptable segmentation，SAM2 扩展到图片和视频。它们不是传统意义的“小模型”，但在 CV 产品里经常作为分割能力模块出现；SAM 的轻量 mask decoder 可导出 ONNX，在浏览器等环境运行。

适合：

- 用户点选/框选后出 mask；
- 和 YOLO 检测框结合做实例分割；
- 视频目标分割试验（SAM2）。

风险：

- 本体不轻；
- 没有语义类别；
- 通常需要检测器或交互提示配合。

### InstantHMR

InstantHMR 是一个很值得单独列出来的专项小模型：它不是通用 VLM，也不是普通姿态估计，而是 **Human Mesh Recovery（人体 3D mesh 恢复）**。README 说明它可以从图像中恢复每个人的 3D body：姿态、体型、70 个 2D/3D keypoints，以及 Momentum Human Rig（MHR）全身 mesh。

公开 README 给出的模型规模非常符合“小模型”定义：

| 模型 | 参数量 | 典型定位 |
| --- | ---: | --- |
| nano | 20.0M | 最轻，非商用权重 |
| tiny | 20.3M | 轻量，非商用权重 |
| small | 24.4M | 精度/速度折中，非商用权重 |
| medium | 32.2M | 默认高精度，非商用权重 |
| medium-commercial | 32.2M | 商用可用训练集版本，但精度低于 medium |

它的价值在于：

- 手机端可跑：README 写明约 5ms/person on phone NPU；
- 桌面 GPU 极快：模型本体约 1ms/person；
- 输出比 2D pose 更丰富：2D/3D keypoints、人体 shape、完整 mesh；
- 有 ONNX、TensorRT、CoreML 等部署线索；
- 训练数据和 pipeline 指向 SAM 3D Body annotations。

但要注意：

- 它是人体 3D 专项模型，不适合替代 YOLO、OCR、VLM；
- demo 端到端速度会被 person detector 拖慢，README 里也提到 RF-DETR medium 是慢阶段；
- 权重许可证要细看：代码主体 Apache-2.0，但权重走 SAM License；nano/tiny/small/medium 因训练图片来源限制为 non-commercial，`medium-commercial` 才是商业使用优先候选；
- 如果产品只需要 2D 骨架，MediaPipe/YOLO-pose 可能更轻；如果需要 3D avatar、虚拟试衣、动作驱动，InstantHMR 才更对口。

结论：**InstantHMR 应作为“人体 3D/动作理解”专项高优候选加入调研，不应归到通用 CV 小模型或通用 VLM 排名里。**

### SAM 3D Body Dataset

你给的 `facebook/sam-3d-body-dataset` 是数据集，不是推理模型。当前 Hugging Face 数据集页面在本环境提示 restricted，需要登录/申请访问。

通过 Meta 的 `sam-3d-body` README 可以确认：SAM 3D Body 是单图 full-body 3D human mesh recovery 模型，基于 Momentum Human Rig（MHR），支持 2D keypoints、mask 等 prompt；其数据集发布在 Hugging Face，并用于 full-body human mesh recovery 的训练/处理流程。

它在选型里的意义：

- 如果要训练或微调人体 3D mesh recovery 模型，它是重要数据源；
- 如果只做推理，不一定需要直接下载 dataset，可以先用 InstantHMR 或 SAM 3D Body checkpoint；
- 因为 gated/restricted，必须单独评估访问资格、许可证、数据合规和商用约束。

## 4. 多人场景下单人物识别：开源/学术数据集

### 先给数据集结论

如果你说的“单人物识别”是“在多人画面中找出指定人”，第一优先级是 **Person Search 数据集**：

1. **CUHK-SYSU**：最经典的 person search benchmark。官方 `person_search` 仓库 README 明确说数据集需要邮件申请，且 academic only。它非常贴合“整张多人场景图里找 query person”，但不能默认商用。
2. **PRW**：另一个经典 person search benchmark，基于监控场景帧，常和 CUHK-SYSU 一起出现。当前环境里原作者域名解析失败，建议后续用论文、镜像或机构下载入口二次确认。

如果你要的是“先检测出每个人，再判断是不是同一个人”，第二优先级是 **Person ReID 数据集**：

1. **Market-1501**：ReID 入门基准，FastReID 官方数据集说明里列了下载方式和目录结构。适合先做 embedding baseline。
2. **MSMT17**：比 Market-1501 更难，跨光照、跨时间、跨摄像头更复杂，适合做鲁棒性验证。
3. **CUHK03**：老牌数据集，可作为历史比较。
4. **DukeMTMC-reID**：论文和旧 benchmark 里常见，但 DukeMTMC 系列有撤回/许可争议，新项目不建议依赖，尤其不要直接用于商业产品。

如果你要的是“多人视频里先稳定框住和跟住人”，第三优先级是 **MOT 数据集**：

1. **MOT17**：官方归档页可访问，提供 `MOT17.zip`，页面显示训练集 21 sequences、2,355 tracks、564,228 boxes；许可证是 CC BY-NC-SA 3.0，非商用。它适合训练/评估检测与跟踪前置，不是直接的跨镜头身份识别数据集。
2. **MOT20**：更拥挤，适合压测遮挡和密集人群，但需要再次核当前下载页和许可证。

### 推荐训练/评测链路

最务实的 pipeline 是：

1. **多人检测/跟踪**：YOLO11n/s 或 RT-DETR 类检测器 + ByteTrack/BoT-SORT，在 MOT17/MOT20 上验证框和 track 稳定性。
2. **目标人特征抽取**：FastReID / TransReID / OSNet 类 ReID 模型，在 Market-1501、MSMT17 上先跑 embedding baseline。
3. **整图找人**：用 CUHK-SYSU / PRW 做 person search 评测，指标看 mAP、top-1，而不是只看检测 mAP。
4. **业务数据闭环**：最后必须采一批真实多人场景业务图，标 query person、干扰人、遮挡、背影、换装、光照，并独立测误识别率。

### 数据合规提醒

行人 ReID / Person Search 数据集常包含真实监控或街景人物，很多只允许 research / academic use。即使代码是开源的，数据也未必可商用。用于商业产品前建议逐项确认：

- 数据集许可是否允许商业使用；
- 是否允许训练可上线模型；
- 是否要求署名、非商用或相同方式共享；
- 是否涉及人脸、步态、身体特征等敏感生物识别合规；
- 是否能用自有授权数据替代公开 benchmark。

结论：**SAM 3D Body Dataset 是人体 3D 模型训练/评测的数据资产，不是可直接部署的小模型；应标为 gated 数据源。**

## 4. 推荐组合

### 组合 1：最快产品原型

- Gemini Flash/Lite 或 Claude Haiku 或 OpenAI 低成本视觉模型：负责看图理解、JSON 输出。
- YOLO11n：负责确定性目标检测。
- PaddleOCR：负责 OCR。

优点：最快上线，专用任务有确定性兜底。\
缺点：API 和本地模型混合，链路稍复杂。

### 组合 2：本地优先、成本可控

- Qwen2.5-VL-3B：复杂图片理解和结构化输出。
- Florence-2-base：多任务轻量 CV baseline。
- YOLO11n/s：检测。
- PaddleOCR：OCR。
- MobileCLIP-S0：检索和分类。

优点：数据可控，长期成本好。\
缺点：需要 GPU/推理服务维护。

### 组合 3：移动端/边缘轻量

- MobileCLIP-S0：图文检索/分类。
- YOLO11n：检测。
- PaddleOCR tiny/small：OCR。
- SmolVLM-500M：简单图片描述/VQA。

优点：轻量、低延迟。\
缺点：复杂推理和文档结构化能力有限。

### 组合 4：人体 3D / Avatar / 动作驱动

- InstantHMR：从单人/多人图像恢复 3D body mesh、体型和 2D/3D keypoints。
- RF-DETR / YOLO：做人框检测，避免 detector 成为瓶颈时可换更轻检测器。
- SAM 3D Body / Dataset：作为更上游的模型/数据参考，用于微调、评测或高精度方案探索。

优点：输出直接进入 avatar、3D 可视化、动作理解、虚拟试衣等场景。\
缺点：专项强，泛化到普通 CV 产品价值有限；许可证和 gated dataset 要先过一遍。

## 5. 选型评分维度

建议后续对候选模型按 1-5 分评测：

| 维度 | 说明 |
| --- | --- |
| 准确率 | 用业务样本，不只看公开榜 |
| 延迟 | P50 / P95，区分冷启动和热启动 |
| 成本 | API token/image 成本或 GPU 成本 |
| 输出稳定性 | JSON 成功率、坐标稳定性、OCR 错误率 |
| 部署复杂度 | 依赖、量化、服务化、监控 |
| 许可证 | 商用、再分发、数据保留 |
| 可微调性 | LoRA、全参、蒸馏、数据闭环 |

## 6. 下一步建议

1. 先明确你的目标产品场景：检测、OCR、图片理解、图文检索、文档解析，哪个是主任务。
2. 从 `data/model_matrix.csv` 选 5-8 个候选进入实测。
3. 建一个最小 benchmark：50-200 张业务图片，固定输入、固定期望输出。
4. 对 API 模型测 JSON 稳定性和成本；对本地模型测 P95 延迟和显存。
5. 最后再决定是纯 API、纯本地，还是混合架构。
