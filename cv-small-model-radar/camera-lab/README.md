# 浏览器摄像头实时检测 / 跟踪 / SAM 抠图

## 当前版本 v2.0

- 分割升级为 SAM 2.1 Tiny，在目标 ROI 上执行逐帧分割；未接入 SAM 2 长时视频记忆，不应称为完整视频传播。
- 跟踪加入低分辨率稀疏光流和速度预测，用于移动与短暂漏检；仍不是长期 ReID，遮挡和相似对象交叉不能保证不换 ID。
- 默认选择画面中央人物；取消后不自动重新选择，按钮/画布按显示帧的 track ID 切换目标。
- 页面和脚本 no-store，页面标记 v2.0。状态区区分未选择、分割生效与丢失。
- 3 项跟踪单元测试通过；真实模型平移图像序列目标 ID 一致、mask 随移动改变；WebSocket、取消、Origin 拒绝和浏览器合成摄像头停止流程通过。
- 本轮测试：GPU 热推理约 70–79ms，浏览器结果间隔约 347ms（2.8 FPS）。网络条件不同，不应与此前测试推断为速度保证；本轮重点改善选择和分割链路，不承诺达到 15 FPS。
- 模型权重 `models/sam2.1_t.pt`；保留 MobileSAM 权重用于对照。SAM 2 二值遮罩不等于精细人像 alpha matting。

独立 GPU 开发 Demo，不改 LifeYouMe 共享 Nginx。

- GPU：`ssh gpu`，Tesla V100 32GB。
- 目录：`/data00/home/lifangjun/services/cv-camera-lab`。
- 监听：`127.0.0.1:18765`，只通过 SSH 转发访问。
- 模型：YOLO11n + MobileSAM。跟踪为检测框 IoU + HSV 外观特征的短时关联，不是长期 ReID，不控制摄像头机械云台。
- 点击检测框：锁定 track ID，逐帧框提示 SAM；点击框外：单帧点提示 SAM。
- 视频不落盘。仅使用内存状态；后台切换/停止会断开连接和摄像头。
- 每个浏览器只允许一帧在途；GPU 全局串行，等待过久返回 busy，不堆积视频。
- 不做公网转发；若后续发布公网，须增加 HTTPS、认证、速率与资源限制。

## 运行

Python 3.11，PyTorch 2.5.1 + CUDA 11.8（适配 V100 与当前驱动）。
独立 `.venv` 安装 `requirements.txt`，将 `yolo11n.pt` 和 `mobile_sam.pt` 放在 `models/`。

```bash
cd /data00/home/lifangjun/services/cv-camera-lab
.venv/bin/uvicorn server:app --host 127.0.0.1 --port 18765 --ws-max-size 1000000
```

本机：

```bash
ssh -N -L 127.0.0.1:18766:127.0.0.1:18765 gpu
```

访问 `http://localhost:18766/`，点击“开启摄像头”并授权。本机 18765 已被其它服务占用，所以本次使用 18766。

服务已安装为 `systemctl --user status cv-camera-lab`，可用 `systemctl --user restart cv-camera-lab` 重启本服务。
SSH 转发关闭后本机地址失效，重新运行转发命令即可。

## 2026-11-26 验证

### 描边与响应修复

- SAM 遮罩提取真实外轮廓，亮绿描边配深色外沿，区别于橙色检测框。
- 默认采样上限改为 15 FPS；响应返回后尽快获取最新帧，仍只有一帧在途。
- 服务器不再回传 JPEG；浏览器保留对应采样帧，减少重复编码和下行负载。
- 同一公开静态测试图片、浏览器与 SSH 链路下，结果间隔中位数从 448ms 降为 231ms（约 2.2 → 4.3 FPS）。不是移动目标精度或所有网络条件下的保证。
- 此次未更换 SAM 模型，修复的是轮廓显示及帧调度/传输链路。

- CUDA 实际加载 YOLO11n 和 MobileSAM，公开 bus 测试图片识别出公交车与多人。
- WebSocket 连续 3 帧目标 ID 一致，返回 640×480 二值 mask；测试热推理 67–73ms，不含网络与浏览器开销。
- 取消目标清空分割；跨站 Origin 请求被拒绝。
- 浏览器使用合成摄像头验证实际 GPU 推理、停止后释放 MediaStream。
- 桌面 1440px 和手机 390px 布局检查无横向溢出。
- 没有使用用户真实摄像头进行自动测试；实际拍摄的跟踪精度仍需用户试用验证。

## 许可与限制

Ultralytics 采用 AGPL-3.0 / 商业许可路线；MobileSAM 需遵循上游模型许可。当前为开发验证，商用部署前逐项审查。
COCO 检测为有限类别；SAM 二值遮罩并非头发/玻璃透明 alpha matting。
快速移动、遮挡和相似对象交叉可能产生 ID switch，不能保证“永不换人”。
