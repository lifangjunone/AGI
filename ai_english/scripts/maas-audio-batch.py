"""Runs on Tencent via SSH; dedicated credential never leaves the server."""
import base64
import json
import sys
import urllib.request
from pathlib import Path

key = Path("/etc/lifeyoume-maas/ai-english-credentials/ai-english.key").read_text().strip()
tasks = json.load(sys.stdin)
if not isinstance(tasks, list) or len(tasks) > 500:
    raise SystemExit("Invalid batch")
for task in tasks:
    request = urllib.request.Request(
        "http://127.0.0.1:43280/v1/audio/speech",
        data=json.dumps({
            "model": "lym-tts-english", "voice": "voice-0",
            "input": task["text"], "speed": task["speed"], "response_format": "wav",
        }).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=35) as response:
        audio = response.read()
        if audio[:4] != b"RIFF" or audio[8:12] != b"WAVE" or len(audio) < 1000:
            raise SystemExit("Invalid generated audio")
        print(json.dumps({
            "id": task["id"], "audio": base64.b64encode(audio).decode(),
            "model": response.headers.get("x-lifeyoume-model-revision"),
        }), flush=True)
