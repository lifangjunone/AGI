# 社区开源实时分割与跟踪项目调研

日期：2026-11-26。依据公开 README、许可文件及部分源码核验；未安装运行这些上游项目，不把作者性能数字当作本机实测。未核验当前 issue 活跃度与最新 commit，因此“成熟”表示已有明确实现/使用接口，不表示维护或生产质量保证。

## 结论

不要继续把手写 IoU/颜色/光流关联当作最终视频分割方案。通用物体需要有时间记忆的 mask propagation；人像抠图需要 alpha matting。两者不应混用。

| 项目 | 真实用途 | 浏览器摄像头开箱程度 | 当前选择 |
|---|---|---|---|
| PeterL1n/RobustVideoMatting | 带循环状态的人像视频抠像，输出 foreground + alpha | 官方 Webcam Demo、TF.js starter code | 人像首选 |
| Gy920/segment-anything-2-real-time | SAM 2/2.1 live stream，load_first_frame/add_new_prompt/track(frame) | Python camera predictor，不是完整浏览器产品 | 通用物体实时首选候选 |
| hkchengrex/Cutie | 带对象记忆的视频分割传播，首帧 mask 后逐帧 step | Python API + 桌面 GUI；需要浏览器桥接 | 通用目标跟随对照基线 |
| IDEA-Research/Grounded-SAM-2 | 文本定位 + SAM 2 视频跟踪 | 主要视频文件 demos，不应当作低延迟 webcam 成品 | 自动定位/离线视频 |
| z-x-yang/Segment-and-Track-Anything | SAM 关键帧分割 + DeAOT 多对象传播 | WebUI 支持视频/图像序列；摄像头实时需另验 | 可研究，非第一替换候选 |
| facebookresearch/sam2 | 官方视频记忆、SAM 2.1、官方前后端 Demo | React/Vite + Flask/GraphQL，非确认的 live webcam 即插即用 | 官方基线和权威参考 |
| hkchengrex/Tracking-Anything-with-DEVA | 检测/分割与时间传播解耦，(semi-)online融合 | 不是现成摄像头 Web app；可能有额外时延 | 多对象/长视频参考 |

## 1. 人像：Robust Video Matting

- 官方 README 明确是 human video matting，循环网络带 temporal memory，不需点/框提示。
- 有浏览器摄像头 Demo：[官方 Webcam Demo](https://peterl1n.github.io/RobustVideoMatting/#/demo)。
- [TF.js 分支](https://github.com/PeterL1n/RobustVideoMatting/tree/tfjs)含 starter index.html。
- PyTorch、TorchScript、ONNX、TF.js、CoreML 权重路线完整；README 推荐 MobileNetv3。
- alpha 是连续透明度，更适合头发/人像背景替换，通用 SAM 二值 mask 不具备相同用途。
- 不是通用物体检测，也不能自动保证多人分别有稳定身份。
- GPL-3.0 路线，闭源商业产品不能默认可直接嵌入；需审查软件/权重授权与部署分发方式。
- README 的 GTX1080Ti 性能数字是作者条件下结果，不代表 V100 + SSH + 浏览器实测。

## 2. 通用物体：SAM2 real-time

- [代码库](https://github.com/Gy920/segment-anything-2-real-time)明示 live video stream。
- 核验 `sam2_camera_predictor.py`：`track(img)`调用 `track_step` 并 `run_mem_encoder=True`，不是每帧重新框提示。
- `_manage_memory_obj` 将历史非条件帧保留在 `num_maskmem` 范围内；仍须验证全部会话状态是否有界。
- 提供 512 分辨率 Tiny 配置和编译路线；README 的示例变量名存在不一致，集成前不能直接复制当作已验证程序。
- Apache-2.0 许可文件已读取；依赖和权重另核。
- V100 原生不支持 BF16。示例 `autocast(...bfloat16)`不能照搬；FP32 correctness baseline 后再验证 FP16，关闭/兼容 BF16 内部转换。
- Python 摄像头 API 并非浏览器视频。需要薄传输桥、每会话独立状态、选点/修改 mask、失踪提示、状态释放、背压。

## 3. 通用跟随：Cutie

- [代码库](https://github.com/hkchengrex/Cutie)是 CVPR2024 工作，XMem 后续方案。
- 官方 scripting demo 先 `processor.step(image, mask, objects)`，后续 `processor.step(image)`，真正利用对象记忆。
- 有添加/删除对象示例，适合将检测/SAM仅用于初始化或修正，后续交给 Cutie。
- 有交互桌面 GUI，不是已确认的浏览器 webcam 成品。
- 主代码 MIT；GUI 的 RITM 等再分发部分遵循各自许可，不能只看顶层 MIT。
- 公开前置 PyTorch1.12+，版本要求与本机可选兼容；V100 FPS/精度仍待实测。

## 4. 不优先直接替换的项目

- Grounded-SAM-2：文本检测、分割、视频跟踪非常相关，但常见流程加载视频帧。部分 DINO-X/Grounding DINO1.5/1.6 示例调用外部 API，不是全部纯本地开源。本地应选择公开 Grounding DINO/Florence2 路线。
- SAM-Track：SAM + DeAOT 的关键帧/传播解耦正确，WebUI较完整，但代码/依赖较旧，顶层 LICENSE 路径此次返回404，不能假设宽松商用。
- 官方 SAM2 Demo：有现成 UI/后端用于交互视频，浏览器外观完整不等于摄像头实时工作流已打通。
- DEVA：(semi-)online/双向融合可能引入等待，不宜未经测量就追求最低摄像头时延。

## 推荐替换顺序

1. 用 RVM 官方浏览器 Demo测试实际人像，先证明目标效果是否符合预期。
2. 通用物体在 GPU 独立环境运行 SAM2 real-time camera predictor 与 Cutie，用同一测试视频比较。
3. 仅给胜出者接浏览器传输和交互；不再自行重写核心跟踪器。
4. 原服务保留，独立端口验收，不直接覆盖。

验收必须包含：真实运动、转身、手遮脸、离开再回来、同类交叉、小物体。记录 mask IoU/J&F或人工标注子集、ID switch、首帧/热推理、端到端P50/P95、有效FPS、长运行显存。平移静态图片只可作为基础回归，不能当作真实跟踪效果证明。

## 已读取来源

- https://github.com/PeterL1n/RobustVideoMatting
- https://github.com/PeterL1n/RobustVideoMatting/blob/master/documentation/inference.md
- https://github.com/PeterL1n/RobustVideoMatting/tree/tfjs
- https://github.com/Gy920/segment-anything-2-real-time
- https://github.com/Gy920/segment-anything-2-real-time/blob/main/sam2/sam2_camera_predictor.py
- https://github.com/hkchengrex/Cutie
- https://github.com/IDEA-Research/Grounded-SAM-2
- https://github.com/z-x-yang/Segment-and-Track-Anything
- https://github.com/facebookresearch/sam2
- https://github.com/facebookresearch/sam2/tree/main/demo
- https://github.com/hkchengrex/Tracking-Anything-with-DEVA
