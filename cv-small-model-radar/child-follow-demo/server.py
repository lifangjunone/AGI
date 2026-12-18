"""Development-only selected-person follow demo. Never sends actuator commands."""
import asyncio
import base64
import io
import json
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

import cv2
import numpy as np
import torch
from PIL import Image
from fastapi import FastAPI, WebSocket
from fastapi.responses import FileResponse
from hydra import initialize_config_dir, compose
from omegaconf import open_dict
from ultralytics import YOLO, SAM

ROOT = Path(__file__).resolve().parent
VENDOR = ROOT / "vendor/Cutie-main"
sys.path.insert(0, str(VENDOR))
from cutie.model.cutie import CUTIE
from cutie.inference.inference_core import InferenceCore
from cutie.inference.utils.args_utils import get_dataset_cfg

with initialize_config_dir(version_base="1.3", config_dir=str(VENDOR / "cutie/config")):
    cfg = compose(config_name="eval_config", overrides=["dataset=generic"])
get_dataset_cfg(cfg)
cfg.max_internal_size = 320
with open_dict(cfg.model):
    cfg.model.resnet_model_path = str(ROOT / "models")
network = CUTIE(cfg).cuda().eval()
network.load_weights(torch.load(ROOT / "models/cutie-base-mega.pth", map_location="cpu", weights_only=True))
detector = YOLO(str(ROOT / "models/yolo11n.pt"))
sam = SAM(str(ROOT / "models/sam2.1_t.pt"))
app = FastAPI()
gate = asyncio.Lock()


def decode(raw):
    if len(raw) > 1_000_000:
        raise ValueError("视频帧超限")
    with Image.open(io.BytesIO(raw)) as im:
        if min(im.size) < 32 or max(im.size) > 1280:
            raise ValueError("尺寸超限")
    frame = cv2.imdecode(np.frombuffer(raw, np.uint8), 1)
    if frame is None:
        raise ValueError("无法解码")
    return frame


class Session:
    def __init__(self):
        self.processor = None
        self.last = None
        self.objects = []
        self.pending = None
        self.center = None
        self.initial_area = 0
        self.frames = 0
        self.failed = False
        self.history = {}
        self.init_frame = None

    @torch.inference_mode()
    def process(self, raw):
        started = time.perf_counter()
        frame = decode(raw)
        h, w = frame.shape[:2]
        binary = np.zeros((h, w), np.uint8)
        if self.pending is not None and self.last is not None:
            # Initialize from precisely the frame shown when the user selected.
            box = self.pending
            self.pending = None
            initial = self.init_frame
            result = sam.predict(initial, bboxes=[box], device=0, imgsz=512, verbose=False)[0]
            if result.masks is None:
                raise ValueError("未分割出目标，请重新选择")
            mask = cv2.resize(result.masks.data[0].cpu().numpy(), (initial.shape[1], initial.shape[0]), interpolation=0)
            self.processor = InferenceCore(network, cfg=cfg)
            self.center = None
            self.failed = False
            self.frames = 0
            self.initial_area = int((mask > .5).sum())
            self.processor.step(self.tensor(initial), torch.from_numpy((mask > .5).astype(np.uint8)).cuda(), objects=[1], force_permanent=True)
            self.init_frame = None
        if self.processor is not None and not self.failed:
            prob = self.processor.step(self.tensor(frame))
            binary = (self.processor.output_prob_to_mask(prob).cpu().numpy() == 1).astype(np.uint8)*255
            # This is an observability heuristic, NOT an identity confidence.
            area = int((binary > 0).sum())
            if area < max(30, self.initial_area*.08):
                self.failed = True
                binary[:] = 0
        if self.processor is None or self.failed:
            result = detector.predict(frame, classes=[0], conf=.3, imgsz=640, device=0, verbose=False)[0]
            self.objects = [{"id":i+1, "box":b.xyxy[0].cpu().tolist(), "label":"person",
                             "confidence":round(float(b.conf.item()),3)} for i,b in enumerate(result.boxes)]
        paths, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        contours = [cv2.approxPolyDP(p,1,True).reshape(-1,2).tolist() for p in paths if cv2.contourArea(p)>10]
        crop, advice = None, "等待选择目标"
        if binary.any():
            ys, xs = np.where(binary > 0)
            x, y = float(xs.mean()), float(ys.mean())
            self.center = np.array([x,y]) if self.center is None else .65*self.center+.35*np.array([x,y])
            ch = min(h, max(160, int((ys.max()-ys.min())*1.6)))
            cw = min(w, int(ch*16/9))
            ch = min(h, int(cw*9/16))
            left = int(np.clip(self.center[0]-cw/2,0,w-cw))
            top = int(np.clip(self.center[1]-ch/2,0,h-ch))
            crop = [left,top,left+cw,top+ch]
            ex, ey = (x-w/2)/w, (y-h/2)/h
            advice = ("保持" if abs(ex)<.08 else ("向右" if ex>0 else "向左")) + " / " + ("保持" if abs(ey)<.08 else ("向下" if ey>0 else "向上"))
        if self.frames >= 1800:
            self.failed = True
            binary[:] = 0
            crop = None
            contours = []
        if self.failed:
            advice = "STOP：目标不可见，请人工重新确认"
        self.last = frame
        self.frames += 1
        self.history[self.frames] = (frame, self.objects.copy())
        while len(self.history)>3:
            del self.history[min(self.history)]
        ok, png = cv2.imencode(".png", binary)
        return {"sequence":self.frames,"width":w,"height":h,"objects":self.objects if self.processor is None or self.failed else [],
                "mask":base64.b64encode(png).decode() if binary.any() else None,
                "contours":contours,"crop":crop,"advice":advice,
                "status":"lost" if self.failed else ("tracked" if binary.any() else "selecting"),
                "inference_ms":round((time.perf_counter()-started)*1000)}

    @staticmethod
    def tensor(frame):
        return torch.from_numpy(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB).copy()).permute(2,0,1).cuda().float()/255


@app.get("/health")
def health():
    return {"status":"ready","version":"Cutie-1","hardware_control":False}


@app.get("/{filename:path}")
def file(filename: str):
    filename = filename or "index.html"
    if filename not in ("index.html","app.js","style.css"):
        return FileResponse(ROOT / "web/index.html", status_code=404)
    return FileResponse(ROOT / "web" / filename, headers={"Cache-Control":"no-store"})


@app.websocket("/ws")
async def stream(ws: WebSocket):
    origin = urlparse(ws.headers.get("origin",""))
    if origin.netloc != ws.headers.get("host") or origin.hostname not in ("localhost","127.0.0.1"):
        await ws.close(code=1008)
        return
    await ws.accept()
    session = Session()
    revision = 0
    try:
        while True:
            packet = await asyncio.wait_for(ws.receive(),60)
            if packet["type"] == "websocket.disconnect":
                break
            if packet.get("text"):
                if len(packet["text"])>1024:
                    raise ValueError("命令超限")
                cmd = json.loads(packet["text"])
                revision = cmd.get("revision",revision)
                if cmd.get("action") == "clear":
                    session = Session()
                elif cmd.get("action") == "select":
                    point = cmd.get("point",[])
                    if len(point)!=2 or not all(isinstance(v,(int,float)) and 0<=v<=1 for v in point):
                        raise ValueError("坐标无效")
                    displayed = session.history.get(cmd.get("sequence"))
                    if displayed is not None:
                        initial, objects = displayed
                        h,w = initial.shape[:2]
                        hits = [d for d in objects if d["box"][0]<=point[0]*w<=d["box"][2] and d["box"][1]<=point[1]*h<=d["box"][3]]
                        if hits:
                            session.pending = min(hits,key=lambda d:(d["box"][2]-d["box"][0])*(d["box"][3]-d["box"][1]))["box"]
                            session.init_frame = initial
                        else:
                            await ws.send_json({"error":"请点击人物框","revision":revision})
                    else:
                        await ws.send_json({"error":"所选画面已过期，请重新点击","revision":revision})
                continue
            if packet.get("bytes"):
                # Serialize shared network inference; bounded one-frame client.
                acquired = False
                try:
                    await asyncio.wait_for(gate.acquire(), timeout=.2)
                    acquired = True
                    result = await asyncio.to_thread(session.process,packet["bytes"])
                except asyncio.TimeoutError:
                    await ws.send_json({"error":"GPU 正忙，请稍后重试"})
                    continue
                finally:
                    if acquired:
                        gate.release()
                result["revision"] = revision
                await ws.send_json(result)
    except Exception:
        try:
            await ws.send_json({"error":"连接或推理失败，请停止后重新开启"})
            await ws.close(code=1011)
        except Exception:
            pass
    finally:
        session.processor = None
