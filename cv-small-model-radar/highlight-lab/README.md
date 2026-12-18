# 电脑离线个人高光候选 Demo

本机 ONNX YOLO11n（约2.6M参数，ONNX文件约10MB）+ 运动/球接近候选 + FFmpeg导出。
不调用云API、不传比赛视频到服务器。当前不是训练完成的体育事件/长时儿童身份模型。

```bash
cd /Users/bytedance/Desktop/agi/cv-small-model-radar/highlight-lab
.venv/bin/streamlit run app.py --server.address 127.0.0.1 --server.port 18770 --browser.gatherUsageStats false
```

打开 http://localhost:18770，填写本机视频路径，选择清晰时刻和孩子坐标。
先分析120秒短片，人工筛选候选后导出。没有可靠候选就不导出。
输出会保存本机视频路径、采样轨迹、候选JSON和MP4，完成后可自行删除指定输出目录。
场景交叉/身份不确定后停止关联，不能保证90分钟持续身份。真正进球/助攻/抢断模型待开发与授权视频标注。

依赖为本目录独立`.venv`，不修改系统Python；FFmpeg需在PATH。
许可：Ultralytics模型走AGPL/商业授权路线；ONNX Runtime等依赖许可另核，商用前审查。

## 本轮验证

本机真实 ONNX 模型人物检测通过；15秒合成移动图像回归生成30个采样、
1段候选并成功导出可读取 MP4；浏览器页面渲染与服务健康检查通过。
这不是少儿比赛准确性验证，也没有完整90分钟性能测试。
实际授权比赛素材尚未提供，不将该工具声称为可靠的自动体育高光识别系统。
