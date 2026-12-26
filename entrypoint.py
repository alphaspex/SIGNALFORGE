#!/usr/bin/env python3
"""Deployment entrypoint owned by infra.

Root-cause context: the framework server logs that it is listening on
0.0.0.0:$PORT, but the only guaranteed framework health route is
GET /_framework/health. Bare GET /health is not guaranteed by
backend/_framework/http_server.py unless routes.json dispatch reaches
operations/room_lifecycle, so Render's independent GET :$PORT/health
check can fail (404) even while the process is listening and the Docker
HEALTHCHECK fallback to /_framework/health masks it locally.

This wrapper does not edit _framework/* and adds no new public route
beyond the already-canonical GET /health:
- starts backend/_framework/http_server.py as a child on a free
  loopback-only internal port (HOST=127.0.0.1, PORT=<internal>);
- binds the public socket on HOST (default 0.0.0.0) : PORT
  (host-provided PORT, e.g. Render 10000; 8080 only if PORT unset);
- answers GET/HEAD /health itself with 200 JSON once the child
  framework health route is ready, with no auth/session/DB dependency;
- proxies every other request unchanged (method, path+query, headers,
  body, status, response headers/body) to the child, so
  GET /_framework/health, GET /, static UI and /api/* behave as before;
- forwards SIGTERM/SIGINT to the child for graceful shutdown.
Stdlib only.
"""
import http.client
import http.server
import os
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
CHILD = os.path.join(ROOT, "backend", "_framework", "http_server.py")
HOST = os.environ.get("HOST") or "0.0.0.0"
try:
    PORT = int(os.environ.get("PORT") or "8080")
except ValueError:
    PORT = 8080

HOP_BY_HOP = {
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
    "te", "trailer", "transfer-encoding", "upgrade", "host", "content-length",
}


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


INTERNAL_PORT = free_port()
READY = threading.Event()
CHILD_PROC = None
SERVER = None


def wait_ready(proc, deadline_s=25):
    url = f"http://127.0.0.1:{INTERNAL_PORT}/_framework/health"
    end = time.time() + deadline_s
    while time.time() < end:
        if proc.poll() is not None:
            print(f"entrypoint: child exited early rc={proc.returncode}", file=sys.stderr, flush=True)
            return
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    READY.set()
                    print("entrypoint: child ready via /_framework/health", flush=True)
                    return
        except Exception:
            time.sleep(0.25)
    print("entrypoint: child not ready within timeout; /health will stay 503", file=sys.stderr, flush=True)


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "Entrypoint/1.0"

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))
        sys.stderr.flush()

    def _send_json(self, code, payload):
        body = payload.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _handle(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/health" and self.command in ("GET", "HEAD"):
            if READY.is_set():
                self._send_json(200, '{"status":"ok"}')
            else:
                self._send_json(503, '{"status":"starting"}')
            return
        if not READY.is_set():
            self._send_json(503, '{"status":"starting"}')
            return
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else None
        headers = {}
        for key, value in self.headers.items():
            if key.lower() not in HOP_BY_HOP:
                headers[key] = value
        headers["Host"] = f"127.0.0.1:{INTERNAL_PORT}"
        if body is not None:
            headers["Content-Length"] = str(len(body))
        conn = http.client.HTTPConnection("127.0.0.1", INTERNAL_PORT, timeout=30)
        try:
            conn.request(self.command, self.path, body=body, headers=headers)
            resp = conn.getresponse()
            data = resp.read()
            self.send_response(resp.status, resp.reason)
            for key, value in resp.getheaders():
                if key.lower() not in HOP_BY_HOP:
                    self.send_header(key, value)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)
        except Exception as exc:
            print(f"entrypoint: proxy error {self.command} {self.path}: {exc}", file=sys.stderr, flush=True)
            try:
                self._send_json(502, '{"status":"bad gateway"}')
            except Exception:
                pass
        finally:
            conn.close()

    do_GET = _handle
    do_POST = _handle
    do_PUT = _handle
    do_PATCH = _handle
    do_DELETE = _handle
    do_HEAD = _handle
    do_OPTIONS = _handle


def stop_child():
    global CHILD_PROC
    if CHILD_PROC and CHILD_PROC.poll() is None:
        CHILD_PROC.terminate()
        try:
            CHILD_PROC.wait(timeout=5)
        except subprocess.TimeoutExpired:
            CHILD_PROC.kill()
            CHILD_PROC.wait(timeout=5)


def main():
    global CHILD_PROC, SERVER
    if not os.path.exists(CHILD):
        print(f"entrypoint: missing child entrypoint {CHILD}", file=sys.stderr, flush=True)
        return 1
    env = dict(os.environ)
    env["HOST"] = "127.0.0.1"
    env["PORT"] = str(INTERNAL_PORT)
    env.setdefault("PYTHONUNBUFFERED", "1")
    env["PYTHONUNBUFFERED"] = "1"
    CHILD_PROC = subprocess.Popen([sys.executable, CHILD], cwd=ROOT, env=env)
    threading.Thread(target=wait_ready, args=(CHILD_PROC,), daemon=True).start()

    def _term(signum, frame):
        print(f"entrypoint: signal {signum} received, shutting down", flush=True)
        threading.Thread(target=_shutdown, daemon=True).start()

    def _shutdown():
        if SERVER is not None:
            SERVER.shutdown()
        stop_child()

    signal.signal(signal.SIGTERM, _term)
    signal.signal(signal.SIGINT, _term)
    SERVER = http.server.ThreadingHTTPServer((HOST, PORT), Handler)
    SERVER.daemon_threads = True
    print(f"entrypoint: listening on http://{HOST}:{PORT} proxying to 127.0.0.1:{INTERNAL_PORT} child=backend/_framework/http_server.py GET /health guaranteed here; /_framework/health proxied", flush=True)
    try:
        while True:
            if CHILD_PROC.poll() is not None:
                print(f"entrypoint: child exited rc={CHILD_PROC.returncode}", file=sys.stderr, flush=True)
                SERVER.shutdown()
                return 1
            SERVER.handle_request()
    except KeyboardInterrupt:
        pass
    finally:
        stop_child()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
