# Deployment Guide

This repository is a portable, provider-neutral export. It does not depend on any
specific cloud provider, hosting platform, or provider URL. The same files can be
deployed as a static frontend alone, as a single all-in-one service, or split
across two hosts.

## Repository layout (do not move or rename)

- `pages/` — frontend
- `server/` — backend
- `assets/` — static assets
- `registry.json`, `placement_graph.json` — app wiring/topology
- `_framework/` — injected automatically at GitHub export (not present during build rounds)
  - `_framework/shell.html` — frontend entry
  - `_framework/http_server.py` — backend entry

## Runtime contract

- Start command: `python _framework/http_server.py`
- Bind env vars:
  - `HOST` (default `0.0.0.0`)
  - `PORT` (default `8000`) — many hosts inject their own `$PORT` at runtime; the server reads it from the environment, so do not hardcode a port in app code.
- Health endpoint: `GET /_framework/health` (returns HTTP 200 JSON)
- Optional platform env vars (only if your host provides them):
  - `TITANKRON_PUBLIC_URL`
  - `TITANKRON_LOG_INGEST_URL`
  - `TITANKRON_LOG_INGEST_TOKEN`

No third-party Python dependencies are required by the declared imports
(standard library only), so there is no `requirements.txt` to install for the
default export. If dependencies are added later, install them in your image
build before the start command.

## Option A — Frontend alone (static deployment)

Use this when you only need the UI and do not need live backend data, or when
the backend is hosted separately (see Option B, split).

1. Serve the frontend entry (`_framework/shell.html` after export, together with
   `pages/` and `assets/`) from any static file host or web server.
2. Set the frontend's API base URL (see "How frontend and backend connect")
   to the backend's public URL if a backend is used.
3. No Python process, port, or health check is needed for the static host itself.

## Option B — Frontend + backend together

### B1. All-in-one (single host / single container)

One process serves both frontend and backend.

1. Build the container image from the repo root:

   ```sh
   docker build -t app .
   ```

   The included `Dockerfile` uses a pinned `python:3.12-slim-bookworm` base,
   `WORKDIR /app`, copies the whole repo (`COPY . .`), sets
   `ENV HOST=0.0.0.0 PORT=8000`, exposes `8000`, health-checks
   `GET /_framework/health`, and starts with
   `python _framework/http_server.py`.

2. Run it, overriding `PORT` (and `HOST` if needed) to match your host:

   ```sh
   docker run -e PORT=8000 -e HOST=0.0.0.0 -p 8000:8000 app
   ```

   On a VPS or any container platform, set the same env vars in that
   platform's settings instead of using `docker run` flags. If the platform
   injects `$PORT`, the server will bind to it automatically.

3. Verify: `GET http://<host>:<PORT>/_framework/health` returns HTTP 200 JSON.

### B2. Split-hosted (frontend and backend on different hosts)

1. Deploy the backend as in B1 (container, VPS process, or any host that can
   run `python _framework/http_server.py` with `HOST`/`PORT` env vars).
   Note its public base URL, e.g. `https://api.example.com`.
2. Deploy the frontend as static files as in Option A.
3. Point the frontend at the backend using the env-based API base URL
   wiring described below, and allow cross-origin requests from the
   frontend origin if your backend/host requires it.

## How frontend and backend connect (env-based API base URL)

- The frontend must not hardcode a backend hostname, IP, or port.
- Configure an API base URL via environment / host settings (commonly named
  an API base URL variable) set to the backend's public URL:
  - All-in-one: same origin — the API base URL can be empty/relative, or the
    service's own public URL, since one process serves both.
  - Split-hosted: the backend's public URL on its separate host.
- When the frontend is built/served, that configured base URL is used for
  API calls; the backend address (host and `$PORT`) stays a deployment-time
  setting, not a code change.
- Keep secrets out of the frontend: only the public backend base URL belongs
  in frontend configuration. Server-side tokens (if any) belong in backend
  env vars only.

## Container notes

- `.dockerignore` is intentionally narrow (`.git`, `__pycache__`, `*.pyc`,
  `.venv`, `node_modules` if present, etc.) and must not exclude `pages/`,
  `server/`, or `assets/`.
- The image is host-agnostic: no provider lock-in and no hardcoded provider
  URLs. Any Docker/OCI-compatible host, VPS, or custom setup can run it.
- To run without Docker on a VPS: install Python 3.12+, copy the repo,
  export `HOST`/`PORT`, and run `python _framework/http_server.py` under
  your process manager of choice.
