"""Run the local Geometry web app and its POST /api/draw endpoint."""

import argparse
import asyncio
import json
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from drawing import EXAMPLE_PROMPT, draw

STATIC_DIR = Path(__file__).with_name("static")
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}


class GeometryHandler(BaseHTTPRequestHandler):
    timeout = 10

    def do_GET(self):
        asset = STATIC_FILES.get(self.path)
        if asset is None:
            self.send_error(404)
            return

        filename, content_type = asset
        self.send_body(200, content_type, (STATIC_DIR / filename).read_bytes())

    def do_POST(self):
        if self.path != "/api/draw":
            self.send_error(404)
            return

        port = self.server.server_port
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        if port == 80:
            hosts.update({"127.0.0.1", "localhost"})
        origins = {f"http://{host}" for host in hosts}
        origin = self.headers.get("Origin")
        if self.headers.get("Host") not in hosts or (origin is not None and origin not in origins):
            self.send_json(403, {"error": "Open Geometry using its local address."})
            return

        if self.headers.get_content_type() != "application/json":
            self.send_json(415, {"error": "Send the request as JSON."})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if not 0 < length <= 16_384:
            self.send_json(400, {"error": "The request is empty or too large."})
            return

        try:
            request = json.loads(self.rfile.read(length))
        except (ValueError, RecursionError):
            self.send_json(400, {"error": "The request contains invalid JSON."})
            return

        if not isinstance(request, dict):
            self.send_json(400, {"error": "Send a JSON object with a provider and a prompt."})
            return

        provider = request.get("provider")
        prompt = request.get("prompt", "")
        model = request.get("model", "")
        if provider not in ("openai", "google", "anthropic", "example"):
            self.send_json(400, {"error": "Choose a model provider."})
            return
        if provider == "example":
            prompt = EXAMPLE_PROMPT
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 2000:
            self.send_json(400, {"error": "Enter a prompt between 1 and 2,000 characters."})
            return
        if not isinstance(model, str) or len(model) > 200:
            self.send_json(400, {"error": "The model ID must be at most 200 characters."})
            return

        try:
            drawing = asyncio.run(draw(provider, prompt.strip(), model.strip()))
        except Exception:
            traceback.print_exc()
            self.send_json(500, {"error": "The drawing server failed. Check the Python terminal."})
            return

        if "error" in drawing:
            self.send_json(502, drawing)
            return
        self.send_json(200, {"provider": provider, "prompt": prompt.strip(), **drawing})

    def send_json(self, status, data):
        self.send_body(status, "application/json; charset=utf-8", json.dumps(data).encode("utf-8"))

    def send_body(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765, help="Local port (default: %(default)s)")
    args = parser.parse_args()

    with ThreadingHTTPServer(("127.0.0.1", args.port), GeometryHandler) as server:
        print(f"Open http://127.0.0.1:{server.server_port} in your browser.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
