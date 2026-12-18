import asyncio
import base64
import json
import cv2
import numpy as np
from websockets.asyncio.client import connect


async def main():
    image = cv2.imread("test-assets/bus.jpg")
    image = cv2.resize(image, (480, 640))
    raw = cv2.imencode(".jpg", image)[1].tobytes()
    async with connect("ws://127.0.0.1:18765/ws", origin="http://127.0.0.1:18765", max_size=4_000_000) as ws:
        await ws.send(raw)
        r = json.loads(await ws.recv())
        assert r["objects"], r
        bus = next(d for d in r["objects"] if d["label"] == "bus")
        x1, y1, x2, y2 = bus["box"]
        await ws.send(json.dumps({"action": "select_id", "id": bus["id"], "revision": 1}))
        ids = []
        for _ in range(3):
            await ws.send(raw)
            r = json.loads(await ws.recv())
            assert r["status"] == "tracked" and r["mask"], r
            assert r["contours"] and "frame" not in r
            mask = cv2.imdecode(np.frombuffer(base64.b64decode(r["mask"]), np.uint8), 0)
            assert mask.shape == (640, 480) and 0 < (mask > 0).sum() < mask.size
            ids.append(r["selected"])
            print("tracked", r["selected"], "latency", r["inference_ms"], "mask_pixels", int((mask > 0).sum()))
        assert len(set(ids)) == 1
        await ws.send(json.dumps({"action": "clear", "revision": 2}))
        await ws.send(raw)
        r = json.loads(await ws.recv())
        assert r["selected"] is None and r["mask"] is None and r["revision"] == 2
        # Real detector/segmenter on a translated image sequence, not identical frames.
        await ws.send(json.dumps({"action":"select_id", "id":bus["id"], "revision":3}))
        centroids = []
        for dx in (8, 16, 24, 32):
            moved = cv2.warpAffine(image, np.float32([[1,0,dx],[0,1,0]]), (480,640))
            await ws.send(cv2.imencode(".jpg",moved)[1].tobytes())
            r = json.loads(await ws.recv())
            assert r["selected"] == bus["id"] and r["mask"] and r["status"] == "tracked"
            mask = cv2.imdecode(np.frombuffer(base64.b64decode(r["mask"]),np.uint8),0)
            centroids.append(float(np.where(mask>0)[1].mean()))
        assert centroids[-1] > centroids[0]+8, centroids
        print("Moving image sequence: identity and mask motion passed", centroids)
    try:
        async with connect("ws://127.0.0.1:18765/ws", origin="https://evil.invalid"):
            raise AssertionError("Cross-site request accepted")
    except Exception as exc:
        assert "403" in str(exc), exc
    print("WebSocket, stable IDs, real SAM mask, clear and origin rejection passed")


asyncio.run(main())
