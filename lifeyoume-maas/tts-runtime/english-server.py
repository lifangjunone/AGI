"""CPU-only English VITS service, compatible with the MaaS speech gateway."""
import io
import json
import math
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sherpa_onnx
import soundfile as sf

MODEL = Path(os.getenv("TTS_MODEL_DIR", "/models"))
REVISION = "sherpa-vits-ljs-2024-04-22"
TOKEN = os.environ["TTS_INTERNAL_TOKEN"]
slots = threading.BoundedSemaphore(3)
generation_lock = threading.Lock()
config = sherpa_onnx.OfflineTtsConfig(
    model=sherpa_onnx.OfflineTtsModelConfig(
        vits=sherpa_onnx.OfflineTtsVitsModelConfig(
            model=str(MODEL / "vits-ljs.onnx"),
            lexicon=str(MODEL / "lexicon.txt"),
            tokens=str(MODEL / "tokens.txt"),
        ),
        provider="cpu", num_threads=1,
    ), max_num_sentences=1,
)
if not config.validate():
    raise RuntimeError("Invalid English VITS configuration")
started = time.perf_counter()
tts = sherpa_onnx.OfflineTts(config)
print(json.dumps({"loadedSeconds": round(time.perf_counter()-started, 3), "model": REVISION}), flush=True)

class Handler(BaseHTTPRequestHandler):
    def json(self, status, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/health/live", "/health/ready"):
            return self.json(200, {"ok": True, "model": REVISION, "language": "en-US", "voices": ["voice-0"]})
        if self.path == "/v1/models":
            if self.headers.get("Authorization") != f"Bearer {TOKEN}":
                return self.json(401, {"error": "unauthorized"})
            return self.json(200, {"data": [{"id": REVISION}]})
        return self.json(404, {"error": "not_found"})

    def do_POST(self):
        if self.path != "/v1/audio/speech":
            return self.json(404, {"error": "not_found"})
        if self.headers.get("Authorization") != f"Bearer {TOKEN}":
            return self.json(401, {"error": "unauthorized"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 65536:
                return self.json(413, {"error": "invalid_size"})
            payload = json.loads(self.rfile.read(length))
            text = " ".join(str(payload.get("input", "")).split())
            speed = float(payload.get("speed", 1))
            if not text or len(text) > 500 or not math.isfinite(speed) or not .5 <= speed <= 2:
                return self.json(400, {"error": "invalid_input_or_speed"})
            if str(payload.get("voice", "voice-0")) not in ("voice-0", "0"):
                return self.json(400, {"error": "English model supports voice-0 only"})
            if payload.get("response_format", "wav") != "wav":
                return self.json(400, {"error": "wav_only"})
        except (ValueError, TypeError):
            return self.json(400, {"error": "invalid_json"})
        if not slots.acquire(blocking=False):
            return self.json(429, {"error": "queue_full"})
        try:
            started = time.perf_counter()
            with generation_lock:
                audio = tts.generate(text, sid=0, speed=speed)
            if len(audio.samples) == 0:
                return self.json(422, {"error": "empty_audio"})
            out = io.BytesIO()
            sf.write(out, audio.samples, audio.sample_rate, format="WAV", subtype="PCM_16")
            body = out.getvalue()
            self.send_response(200)
            for key, value in {
                "Content-Type": "audio/wav", "Content-Length": str(len(body)),
                "X-TTS-Model": REVISION, "X-TTS-Voice": "voice-0",
                "X-TTS-Latency-Ms": str(round((time.perf_counter()-started)*1000)),
            }.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)
        except Exception as error:
            print(json.dumps({"error": type(error).__name__}), flush=True)
            self.json(500, {"error": "generation_failed"})
        finally:
            slots.release()

ThreadingHTTPServer(("0.0.0.0", 43282), Handler).serve_forever()
