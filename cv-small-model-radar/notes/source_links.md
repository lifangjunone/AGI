# Source links and verification notes

调研时间：2026-11-20（Asia/Shanghai）

## 已读取/可访问来源

- OpenAI Models: https://platform.openai.com/docs/models
- Google Gemini API Models: https://ai.google.dev/gemini-api/docs/models
- Anthropic Claude Models overview: https://platform.claude.com/docs/en/models/overview
- Qwen2.5-VL-3B-Instruct: https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct
- SmolVLM-500M-Instruct: https://huggingface.co/HuggingFaceTB/SmolVLM-500M-Instruct
- Microsoft Florence-2-base: https://huggingface.co/microsoft/Florence-2-base
- Ultralytics YOLO11: https://docs.ultralytics.com/models/yolo11/
- PaddleOCR README: https://github.com/PaddlePaddle/PaddleOCR
- Apple MobileCLIP-S0: https://huggingface.co/apple/MobileCLIP-S0
- Hugging Face MobileViT docs: https://huggingface.co/docs/transformers/model_doc/mobilevit
- Meta Segment Anything: https://github.com/facebookresearch/segment-anything
- Meta SAM2: https://github.com/facebookresearch/segment-anything-2
- InstantHMR: https://github.com/Naturalpad-studio/InstantHMR
- InstantHMR Hugging Face model page: https://huggingface.co/momolesang/InstantHMR
- SAM 3D Body GitHub: https://github.com/facebookresearch/sam-3d-body
- SAM 3D Body dataset: https://huggingface.co/datasets/facebook/sam-3d-body-dataset
- FastReID README: https://github.com/JDAI-CV/fast-reid
- FastReID dataset setup docs: https://github.com/JDAI-CV/fast-reid/blob/master/datasets/README.md
- CUHK-SYSU Person Search official code: https://github.com/ShuangLI59/person_search
- MOT17 official archive: https://motchallenge.net/data/MOT17/
- Market-1501 paper: https://www.cv-foundation.org/openaccess/content_iccv_2015/papers/Zheng_Scalable_Person_Re-Identification_ICCV_2015_paper.pdf
- MSMT17 paper: https://arxiv.org/abs/1711.08565
- DukeMTMC-reID paper page: https://openaccess.thecvf.com/content_ICCV_2017/papers/Zheng_Unlabeled_Samples_Generated_ICCV_2017_paper.pdf

## 本轮未完全验证

- MiniCPM-V-2.6：Hugging Face 页面在本环境提示 restricted，需要登录或改用官方 GitHub/论文/ModelScope 来源二次确认。
- SAM 3D Body Dataset：Hugging Face 数据集页面在本环境提示 restricted，需要登录/申请访问；已通过 `facebookresearch/sam-3d-body` README 和 InstantHMR README 交叉确认其用途。
- PRW：原作者域名 `liangzheng.com.cn` 在当前环境解析失败；它仍是经典 Person Search 数据集，但下载入口和许可需要人工复验。
- MOT20：本轮主要验证了 MOT17 官方归档页；MOT20 应按同一 MOTChallenge archive 路径复验下载和许可证。
- LUPerson：本轮作为 ReID 预训练数据集候选列入，但尚未复验当前下载入口和许可文本。
- DukeMTMC-reID：历史常见，但 DukeMTMC 系列存在撤回/许可争议；新项目默认不建议依赖。
- OpenAI 具体“小模型”命名、价格和账号可用性：官方模型页是动态文档，实施前应基于当前账号可见模型列表确认。
- 国内云平台 API（阿里云 DashScope、百度千帆、腾讯混元、火山方舟）的价格/并发/区域/商用条款：本轮先覆盖模型与技术选型，商业采购信息建议单独拉表。

## 后续可补充字段

- 实测延迟：CPU / Apple Silicon / 单卡 GPU / API P50 P95。
- 成本：API 输入图像计费、本地 GPU 成本、批量吞吐。
- 准确率：按业务数据集建立小 benchmark，而不是只看公开榜。
- 输出稳定性：JSON schema 成功率、坐标格式稳定性、OCR 错字率。
- 商用条款：许可证、API 数据保留、私有化可行性。
