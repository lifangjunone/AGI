# CV Small Model Radar

面向“CV 小模型 / 轻量视觉模型”的调研小项目。

本项目把模型按使用方式分成两条线：

- **端侧/私有化小模型**：适合低延迟、低成本、本地部署、可控数据闭环，例如 YOLO、PaddleOCR、Florence-2、MobileCLIP、SmolVLM。
- **平台 API 轻量视觉模型**：适合快速集成“看图 + 推理 + 结构化输出”，例如 Gemini Flash/Lite、Claude Haiku、OpenAI mini/低成本视觉模型、Qwen-VL API。

## 目录

- [docs/auto-highlight-survey.md](docs/auto-highlight-survey.md)：个人比赛高光自动剪辑、商业产品/Agent与手机/相机端侧可行性调研。
- [highlight-lab/README.md](highlight-lab/README.md)：电脑本地 ONNX 小模型候选剪辑 Demo，不上传视频。
- [在线个人高光 Demo](https://lifeyoume.icu/cv-small-models/highlight-web/)：公网分享入口，访问者浏览器运行 ONNX、选人、生成候选并导出无音频 WebM；视频不上传。[实现说明](highlight-web/README.md)。

- [child-follow-demo/README.md](child-follow-demo/README.md)：社区 Cutie 视频记忆的指定人物实时跟随验证版，独立入口 localhost:18768；取景与云台建议，无实体硬件控制。

- [docs/child-sports-auto-follow-product.md](docs/child-sports-auto-follow-product.md)：少儿体育指定人物实时机械跟拍产品逻辑，含相机控制、变焦/对焦、运镜、丢失恢复与安全边界。
- [camera-lab/README.md](camera-lab/README.md)：已部署到 SSH GPU 机的浏览器摄像头检测、跟踪与 MobileSAM 抠图 Demo。

- [docs/cv-small-model-survey.md](docs/cv-small-model-survey.md)：中文调研报告与选型建议。
- [docs/sports-patent-opportunities.md](docs/sports-patent-opportunities.md)：足球球员识别与运动行为特质分析的专利机会地图。
- [data/model_matrix.csv](data/model_matrix.csv)：模型矩阵，便于后续筛选、排序、补充 benchmark。
- [data/dataset_matrix.csv](data/dataset_matrix.csv)：多人场景下单人物识别 / Person Search / ReID 数据集矩阵。
- [data/patent_opportunity_matrix.csv](data/patent_opportunity_matrix.csv)：可申请专利点矩阵。
- [notes/source_links.md](notes/source_links.md)：来源链接与待二次验证事项。

## 当前结论

如果目标是快速做产品原型：

1. **通用图片理解/结构化输出**：优先试 Gemini Flash/Lite、Claude Haiku、Qwen2.5-VL-3B、SmolVLM。
2. **目标检测/分割/姿态**：优先试 YOLO11n/s；如果需要 promptable segmentation，再接 SAM/SAM2。
3. **OCR/文档解析**：优先试 PaddleOCR / PaddleOCR-VL，小模型和生产工具链更完整。
4. **图文检索/分类/Embedding**：优先试 MobileCLIP / SigLIP / CLIP 系列，端侧成本低。
5. **多任务轻量 CV foundation model**：优先试 Florence-2-base/base-ft。
6. **人体 3D/动作理解**：单独看 InstantHMR / SAM 3D Body 这一支，它们是 Human Mesh Recovery，不是通用 VLM。
7. **多人场景下找指定人**：数据集优先从 CUHK-SYSU / PRW 这类 Person Search 开始；如果是跨镜头认人，再看 Market-1501 / MSMT17；如果是视频里先跟踪多人，再看 MOT17/MOT20 做前置检测跟踪。

## Git 源码与大文件

本仓库保留实现、测试与研究材料，以下本地资源因模型权重/10 MB 门禁不进入 Git：

- `highlight-lab/models/yolo11n.onnx` 和 `highlight-web/models/yolo11n.onnx`：相同 YOLO11n ONNX，须使用输入尺寸 320 的兼容导出模型；遵循 Ultralytics 模型许可。
- `highlight-web/vendor/ort-wasm-simd-threaded.wasm`：从 `onnxruntime-web@1.20.1` 包的 `dist/` 恢复，与目录内 JS/MJS 版本匹配。

缺少这些资源时，模型 Demo 不能直接运行；纯跟踪算法回归不依赖模型文件。
恢复后应核对 [本地资源摘要](ASSET_CHECKSUMS.sha256)。生产机器上的模型资源未在本次提交中修改。

## 更新原则

- 每个模型尽量记录：平台、参数量/模型级别、任务、部署方式、许可证、优点、短板、来源链接。
- 对没有公开可访问证据的模型，先标记为“需验证”，不进入强推荐。
- 不把平台 API 模型和本地小模型混为一谈：API 强在推理与产品集成，本地小模型强在成本、延迟和数据可控。
- Person ReID / Person Search 数据集很多是学术研究协议，默认不要假设可商用；用于商业产品前必须逐项确认授权、隐私合规和数据来源。
