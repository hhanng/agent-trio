"""The desktop app: a small web server that only this computer can reach."""
import json
import os
import secrets
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from app.jobs import Jobs  # noqa: E402

PORT = 47615
CLOSE_AFTER = 20


def osascript(*lines):
    args = [x for line in lines for x in ("-e", line)]
    return subprocess.run(["osascript", *args], capture_output=True, text=True)


def pick_folder():
    out = osascript("activate", 'POSIX path of (choose folder with prompt "Chọn folder code để soi")')
    return out.stdout.strip() if out.returncode == 0 else ""


def open_window(url):
    chrome = Path("/Applications/Google Chrome.app")
    if chrome.exists():
        subprocess.Popen(["open", "-na", str(chrome), "--args", f"--app={url}"])
    else:
        subprocess.Popen(["open", url])


class App(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, port, jobs):
        super().__init__(("127.0.0.1", port), Handler)
        self.jobs = jobs
        self.token = secrets.token_urlsafe(24)
        self.viewers = 0
        self.last_seen = time.time()
        self.lock = threading.Lock()
        self.hosts = {f"127.0.0.1:{self.server_port}"}

    def watch(self, delta):
        with self.lock:
            self.viewers += delta
            self.last_seen = time.time()

    def close_when_unused(self):
        while self.viewers or time.time() - self.last_seen < CLOSE_AFTER:
            time.sleep(1)
        self.jobs.stop()
        if self.jobs.thread:
            self.jobs.thread.join(10)
        self.shutdown()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def send(self, body, kind="application/json", status=200):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(data)

    def allowed(self, token):
        return secrets.compare_digest(token or "", self.server.token)

    def do_GET(self):
        if self.headers.get("Host") not in self.server.hosts:
            return self.send({"error": "wrong host"}, status=403)
        url = urlparse(self.path)
        if url.path == "/health":
            return self.send({"app": "agent-trio"})
        if url.path == "/":
            page = (HERE / "index.html").read_text(encoding="utf-8").replace("__TOKEN__", self.server.token)
            return self.send(page.encode(), "text/html; charset=utf-8")
        if url.path.startswith("/fonts/"):
            font = HERE / "fonts" / Path(url.path).name
            if font.suffix == ".woff2" and font.is_file():
                return self.send(font.read_bytes(), "font/woff2")
        if url.path == "/imessage/flow.svg":
            from agents import imessage_bridge

            if imessage_bridge.FLOW_SVG_PATH.is_file():
                return self.send(imessage_bridge.FLOW_SVG_PATH.read_bytes(), "image/svg+xml")
            return self.send({"error": "svg not found"}, status=404)
        if url.path == "/imessage/status":
            query = parse_qs(url.query)
            tok = self.headers.get("X-Token") or query.get("token", [""])[0]
            if not self.allowed(tok):
                return self.send({"error": "wrong token"}, status=403)
            from agents import imessage_bridge

            return self.send(imessage_bridge.dashboard_status())
        if url.path == "/events":
            query = parse_qs(url.query)
            if not self.allowed(query.get("token", [""])[0]):
                return self.send({"error": "wrong token"}, status=403)
            return self.stream(int(self.headers.get("Last-Event-ID") or 0))
        return self.send({"error": "not found"}, status=404)

    def stream(self, last):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.server.watch(1)
        try:
            while True:
                for event in self.server.jobs.after(last, 2):
                    last = event["id"]
                    self.wfile.write(f"id: {last}\ndata: {json.dumps(event, ensure_ascii=False)}\n\n".encode())
                self.wfile.write(b": ok\n\n")
                self.wfile.flush()
        except OSError:
            pass
        finally:
            self.server.watch(-1)

    def do_POST(self):
        if self.headers.get("Host") not in self.server.hosts or not self.allowed(self.headers.get("X-Token")):
            return self.send({"error": "not allowed"}, status=403)
        jobs = self.server.jobs
        try:
            body = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 100_000)) or b"{}")
            if self.path == "/run":
                jobs.start(body.get("agent"), str(body.get("text", "")))
            elif self.path == "/reply":
                jobs.reply(body.get("ask"), body.get("yes") is True)
            elif self.path == "/stop":
                jobs.stop()
            elif self.path == "/pick":
                return self.send({"folder": pick_folder()})
            elif self.path == "/report":
                if jobs.last_report:
                    subprocess.Popen(["open", "-e", str(jobs.last_report)])
            elif self.path == "/imessage/rebuild-voice":
                from agents import imessage_bridge

                try:
                    return self.send({"ok": True, "result": imessage_bridge.rebuild_voice_twin()})
                except Exception as e:
                    return self.send({"error": str(e)[:300]}, status=502)
            else:
                return self.send({"error": "not found"}, status=404)
        except ValueError as e:
            return self.send({"error": str(e)}, status=400)
        return self.send({"ok": True})


def already_running(port):
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"http://127.0.0.1:{port}/health", timeout=2) as r:
            return json.load(r).get("app") == "agent-trio"
    except Exception:
        return False


def detach():
    """Let the icon's process end while the app keeps running on its own."""
    if os.fork():
        os._exit(0)
    os.setsid()
    log = Path.home() / "Library/Logs/AgentTrio.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    out = os.open(log, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    os.dup2(os.open(os.devnull, os.O_RDONLY), 0)
    os.dup2(out, 1)
    os.dup2(out, 2)


def main():
    if "--detach" in sys.argv:
        detach()
    os.chdir(HERE.parent)
    if already_running(PORT):
        return open_window(f"http://127.0.0.1:{PORT}/")
    try:
        server = App(PORT, Jobs())
    except OSError:
        server = App(0, Jobs())
    threading.Thread(target=server.close_when_unused, daemon=True).start()
    open_window(f"http://127.0.0.1:{server.server_port}/")
    server.serve_forever()


if __name__ == "__main__":
    main()
