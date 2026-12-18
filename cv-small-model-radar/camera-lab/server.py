import asyncio
import base64
import json
import time
from pathlib import Path
from urllib.parse import urlparse

import cv2
import numpy as np
import torch
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from ultralytics import SAM, YOLO
from tracking import Tracker

ROOT = Path(__file__).resolve().parent
DEVICE = "0" if torch.cuda.is_available() else "cpu"
MODEL_DIR = ROOT / "models"
detector = YOLO(str(MODEL_DIR / "yolo11n.pt"))
segmenter = SAM(str(MODEL_DIR / "sam2.1_t.pt"))
app = FastAPI()
gate = asyncio.Lock()


def encoded(image, ext, params=None):
    ok, buf = cv2.imencode(ext, image, params or [])
    if not ok:
        raise ValueError("图像编码失败")
    return base64.b64encode(buf).decode()


def infer(raw, tracker, selected, point, use_sam, auto_select=False):
    start = time.perf_counter()
    # Header validation before decompression avoids excessive allocation.
    from PIL import Image
    import io
    with Image.open(io.BytesIO(raw)) as header:
        w, h = header.size
        if w < 32 or h < 32 or w > 1280 or h > 1280:
            raise ValueError("视频帧尺寸超限")
    frame = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if frame is None:
        raise ValueError("无法解码视频帧")
    h, w = frame.shape[:2]
    result = detector.predict(frame, imgsz=640, conf=.35, max_det=30, device=DEVICE, verbose=False)[0]
    detections = []
    for b in result.boxes:
        cls = int(b.cls.item())
        detections.append({"box": b.xyxy[0].cpu().numpy().tolist(),
                           "class_id": cls, "label": result.names[cls],
                           "confidence": round(float(b.conf.item()), 3)})
    objects = tracker.update(frame, detections)
    if auto_select and selected is None and point is None:
        people = [d for d in objects if d["class_id"] == 0]
        if people:
            selected = min(people, key=lambda d: abs((d["box"][0]+d["box"][2])/2-w/2))["id"]
    if point is not None:
        px, py = point[0]*w, point[1]*h
        hits = [d for d in objects if d["box"][0] <= px <= d["box"][2] and d["box"][1] <= py <= d["box"][3]]
        selected = min(hits, key=lambda d: (d["box"][2]-d["box"][0])*(d["box"][3]-d["box"][1]))["id"] if hits else None
    target = next((d for d in objects if d["id"] == selected), None)
    mask_png = None
    contours = []
    sam_ms = 0
    if use_sam and (target or point):
        t = time.perf_counter()
        # Crop around the target: more pixels for the object, fewer distracting
        # objects. The returned mask is mapped back to full-frame coordinates.
        ox, oy, ex, ey = 0, 0, w, h
        if target:
            x1, y1, x2, y2 = target["box"]
            pad = max(x2-x1, y2-y1)*.12
            ox, oy = max(0,int(x1-pad)), max(0,int(y1-pad))
            ex, ey = min(w,int(x2+pad)), min(h,int(y2+pad))
            kwargs = {"bboxes": [[x1-ox, y1-oy, x2-ox, y2-oy]]}
        else:
            kwargs = {"points": [[point[0]*w, point[1]*h]], "labels": [1]}
        segmented = segmenter.predict(frame[oy:ey,ox:ex], imgsz=512, device=DEVICE, verbose=False, **kwargs)[0]
        if segmented.masks is not None and len(segmented.masks.data):
            mask = segmented.masks.data[0].cpu().numpy()
            mask = cv2.resize(mask, (ex-ox, ey-oy), interpolation=cv2.INTER_NEAREST)
            binary = np.zeros((h,w),np.uint8)
            binary[oy:ey,ox:ex] = (mask > .5).astype(np.uint8)*255
            mask_png = encoded(binary, ".png")
            paths, _ = cv2.findContours(binary, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
            contours = [cv2.approxPolyDP(p, 1.0, True).reshape(-1, 2).tolist()
                        for p in paths if cv2.contourArea(p) >= 8]
        sam_ms = (time.perf_counter()-t)*1000
    return {"objects": objects, "selected": selected,
            "status": "tracked" if target else ("point" if point else ("lost" if selected else "detecting")),
            "mask": mask_png, "contours": contours, "width": w, "height": h,
            "inference_ms": round((time.perf_counter()-start)*1000), "sam_ms": round(sam_ms)}, selected


@app.get("/")
def index():
    return FileResponse(ROOT / "web/index.html", headers={"Cache-Control":"no-store"})


@app.get("/app.js")
def script():
    return FileResponse(ROOT / "web/app.js", headers={"Cache-Control":"no-store"})


@app.get("/style.css")
def style():
    return FileResponse(ROOT / "web/style.css")


@app.get("/health")
def health():
    return {"status": "ready", "device": DEVICE, "detector": "YOLO11n",
            "segmenter": "SAM 2.1 Tiny / ROI", "version":"2.0", "retains_video": False}


@app.websocket("/ws")
async def stream(ws: WebSocket):
    # The demo is loopback-only; reject cross-site browser access to its socket.
    origin = urlparse(ws.headers.get("origin", ""))
    host = ws.headers.get("host", "")
    if origin.netloc != host or origin.hostname not in ("localhost", "127.0.0.1"):
        await ws.close(code=1008)
        return
    await ws.accept()
    tracker, selected, point, use_sam, revision = Tracker(), None, None, True, 0
    auto_select = True
    previous_objects = []
    try:
        while True:
            packet = await asyncio.wait_for(ws.receive(), timeout=60)
            if packet["type"] == "websocket.disconnect":
                break
            if packet.get("text"):
                if len(packet["text"]) > 1024:
                    await ws.close(code=1009)
                    break
                command = json.loads(packet["text"])
                revision = int(command.get("revision", revision))
                if command.get("action") == "clear":
                    selected, point = None, None
                    auto_select = False
                elif command.get("action") == "select_id":
                    ident = command.get("id")
                    if not isinstance(ident, int) or ident not in tracker.tracks:
                        await ws.send_json({"error": "目标已离开画面，请重新选择"})
                        continue
                    selected, point, auto_select = ident, None, False
                elif command.get("action") == "select":
                    p = command.get("point")
                    if not isinstance(p, list) or len(p) != 2 or not all(isinstance(v, (int, float)) and 0 <= v <= 1 for v in p):
                        raise ValueError("无效坐标")
                    # Resolve against the last displayed result rather than
                    # the next camera frame. Keep point only for SAM free-point.
                    hits = [d for d in previous_objects if
                            d["box"][0]/output["width"] <= p[0] <= d["box"][2]/output["width"] and
                            d["box"][1]/output["height"] <= p[1] <= d["box"][3]/output["height"]]
                    selected = min(hits, key=lambda d:(d["box"][2]-d["box"][0])*(d["box"][3]-d["box"][1]))["id"] if hits else None
                    point, auto_select = (None if hits else p), False
                elif command.get("action") == "sam":
                    use_sam = bool(command.get("enabled"))
                continue
            raw = packet.get("bytes", b"")
            if not raw or len(raw) > 1_000_000:
                raise ValueError("视频帧超限")
            acquired = False
            try:
                await asyncio.wait_for(gate.acquire(), timeout=.2)
                acquired = True
                output, selected = await asyncio.to_thread(infer, raw, tracker, selected, point, use_sam, auto_select)
                previous_objects = output["objects"]
                point = None
                output["revision"] = revision
                await ws.send_json(output)
            except asyncio.TimeoutError:
                await ws.send_json({"error": "GPU 正忙，请稍后重试"})
            finally:
                if acquired:
                    gate.release()
    except (WebSocketDisconnect, asyncio.TimeoutError):
        pass
    except Exception as exc:
        try:
            await ws.send_json({"error": str(exc)[:180]})
            await ws.close(code=1011)
        except Exception:
            pass
