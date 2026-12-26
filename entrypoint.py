#!/usr/bin/env python3
"""Deployment entrypoint owned by infra.

Preserved health contract (live-verified 200):
- GET/HEAD /health answered here with 200 JSON once child
  GET /_framework/health is ready, no auth/session/DB dependency.
- GET /_framework/health proxied unchanged to child.

Root/page serving fix (no _framework/* edit, no route-contract change):
- Public socket 0.0.0.0:$PORT (host PORT honored, 8080 only if unset)
  proxies every non-/health request unchanged to the child framework
  server on a free loopback port. This explicitly includes GET /,
  GET /page/home, GET /page/room, GET /page/results, /pages/*,
  /assets/*, /_framework/* static assets and /api/* -- none are
  swallowed or 404'd by this entrypoint.
- Root cause of live 404 'No route registered' for / and /page/home
  while health was 200: TITANKRON_FRONTEND_DIR=/app/ pointed the child
  at the container root, which has no index.html/pages_manifest.json
  (they live in /app/frontend/), so the child's static-frontend
  serving never engaged. Fix: resolve the real frontend dir
  (env only if it actually contains index.html/pages_manifest.json,
  else <root>/frontend) and pass that resolved dir to the child.
- Defence-in-depth at this infra layer only: if the child still
  returns 404 for a non-API GET/HEAD page/static path, serve the
  matching existing file from the resolved frontend dir (e.g.
  / -> index.html, /page/home -> pages/home/home.html) instead of
  propagating the 404. /api/* 404s are never masked.
- Forwards SIGTERM/SIGINT to the child. Stdlib only.
"""
import http.client
import http.server
import mimetypes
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


def resolve_frontend_dir():
    candidates = []
    env_dir = os.environ.get("TITANKRON_FRONTEND_DIR")
    if env_dir:
        candidates.append(env_dir)
    candidates.append(os.path.join(ROOT, "frontend"))
    candidates.append(os.path.join(ROOT, "backend", "..", "frontend"))
    candidates.append(ROOT)
    for cand in candidates:
        cand_abs = os.path.abspath(cand)
        if os.path.isfile(os.path.join(cand_abs, "index.html")) or os.path.isfile(os.path.join(cand_abs, "pages_manifest.json")):
            return cand_abs
    fallback = os.path.join(ROOT, "frontend")
    if os.path.isdir(fallback):
        return os.path.abspath(fallback)
    return os.path.abspath(env_dir) if env_dir else ROOT


FRONTEND_DIR = resolve_frontend_dir()


def static_fallback_path(url_path):
    if url_path.startswith("/api/") or url_path in ("/health", "/_framework/health"):
        return None
    decoded = urllib.parse.unquote(url_path)
    candidates = []
    if decoded in ("", "/"):
        candidates.append("index.html")
    elif decoded.startswith("/page/"):
        name = decoded[len("/page/"):].strip("/")
        if name and "/" not in name:
            candidates.extend([
                os.path.join("pages", name, name + ".html"),
                os.path.join("pages", name + ".html"),
                os.path.join("pages", name, "index.html"),
                name + ".html",
                os.path.join("page", name + ".html"),
            ])
        else:
            candidates.append(decoded.lstrip("/"))
    elif decoded.startswith(("/pages/", "/assets/", "/_framework/", "/shared/")):
        candidates.append(decoded.lstrip("/"))
    else:
        ext = os.path.splitext(decoded)[1].lower()
        if ext in {".html", ".js", ".css", ".json", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".woff", ".woff2", ".ttf", ".txt", ".map"}:
            candidates.append(decoded.lstrip("/"))
        else:
            return None
    for rel in candidates:
        abs_path = os.path.abspath(os.path.join(FRONTEND_DIR, rel))
        try:
            if os.path.commonpath([abs_path, FRONTEND_DIR]) != FRONTEND_DIR:
                continue
        except ValueError:
            continue
        if os.path.isfile(abs_path):
            return abs_path
    return None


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

    def _send_file(self, path):
        with open(path, "rb") as fh:
            data = fh.read()
        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _handle(self):
        parsed = urllib.parse.urlparse(self.path)
        # Preserved exactly: canonical health answered here.
        if parsed.path == "/health" and self.command in ("GET", "HEAD"):
            if READY.is_set():
                self._send_json(200, '{"status":"ok"}')
            else:
                self._send_json(503, '{"status":"starting"}')
            return
        if not READY.is_set():
            self._send_json(503, '{"status":"starting"}')
            return
        # Everything else -- /, /page/home, /page/room, /page/results,
        # page/shared static assets, /_framework/health, /api/* -- is
        # forwarded to the child unchanged (method, path+query,
        # headers, body). No non-API GET page route is swallowed here.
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
            status = resp.status
            reason = resp.reason
            resp_headers = resp.getheaders()
            if status == 404 and self.command in ("GET", "HEAD"):
                fallback = static_fallback_path(parsed.path)
                if fallback:
                    print(f"entrypoint: child 404 for {parsed.path}; serving static fallback {fallback}", flush=True)
                    self._send_file(fallback)
                    return
            self.send_response(status, reason)
            for key, value in resp_headers:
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
            try:
                conn.close()
            except Exception:
                pass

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
    # Point child at the real frontend dir (contains index.html),
    # not the container root /app/ which caused / and /page/* 404s.
    env["TITANKRON_FRONTEND_DIR"] = FRONTEND_DIR + os.sep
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
    print(f"entrypoint: listening on http://{HOST}:{PORT} proxying to 127.0.0.1:{INTERNAL_PORT} child=backend/_framework/http_server.py frontend_dir={FRONTEND_DIR} GET /health guaranteed here; /, /page/*, /_framework/health, /api/* proxied unchanged", flush=True)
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
