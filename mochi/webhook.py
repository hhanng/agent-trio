"""Phase 7 prep: local LAN HTTP webhook for hardware triggers (Arduino Uno R4 WiFi sentry / Furbo desk robot).

Not running by default. Start when hardware is ready:
    MOCHI_WEBHOOK_TOKEN="your-local-token" .venv/bin/python mochi/webhook.py
"""
import json
import os
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from mochi import bridge

DEFAULT_PORT = 47620


class WebhookServer(ThreadingHTTPServer):
    allow_reuse_address = True

    def __init__(self, host, port, token, on_wake=None):
        super().__init__((host, port), WebhookHandler)
        self.token = token
        self.on_wake = on_wake or (lambda payload: bridge.wake(run_morning=True))


class WebhookHandler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def _send(self, payload, status=200):
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _authorized(self):
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return False
        return secrets.compare_digest(auth[7:].strip(), self.server.token)

    def do_GET(self):
        if self.path == "/health":
            return self._send({"ok": True, "assistant": "Mochi", "awake": bridge.is_awake()})
        return self._send({"error": "not found"}, status=404)

    def do_POST(self):
        if not self._authorized():
            return self._send({"error": "unauthorized"}, status=401)
        if self.path != "/wake":
            return self._send({"error": "not found"}, status=404)
        length = min(int(self.headers.get("Content-Length") or 0), 16_384)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            return self._send({"error": "invalid json"}, status=400)
        result = self.server.on_wake(body)
        return self._send({"ok": True, "source": body.get("source", "hardware"), "result": result})


def serve(host="0.0.0.0", port=DEFAULT_PORT, token=None):
    tok = (token or os.getenv("MOCHI_WEBHOOK_TOKEN") or "").strip()
    if not tok:
        raise SystemExit("Set MOCHI_WEBHOOK_TOKEN before starting the hardware webhook server.")
    server = WebhookServer(host, port, tok)
    print(f"Mochi hardware webhook listening on http://{host}:{port} (/health, POST /wake)")
    server.serve_forever()


if __name__ == "__main__":
    serve()
