"""Read-only report server; no cloud video upload or model inference."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent / "site"


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        path = unquote(urlsplit(self.path).path)
        if path == "/health":
            body = b'{"status":"ready","service":"cv-small-model-radar","video_upload":false}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path in ("/", "/cv-small-models"):
            self.send_response(302)
            self.send_header("Location", "/cv-small-models/")
            self.end_headers()
            return
        if not path.startswith("/cv-small-models/"):
            self.send_error(404)
            return
        # SimpleHTTPRequestHandler resolves the path safely relative to ROOT.
        super().do_GET()

    def list_directory(self, path):
        self.send_error(404)

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 45710), partial(Handler, directory=str(ROOT))).serve_forever()
