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

## Environment variables — confirmed vs. assumed (req-013 audit)

Audit scope: root `Dockerfile` and this `DEPLOYMENT.md` only. `_framework/*`
was not inspected or edited, and `imports.json` was not created or edited.
Line citations refer to the files as provided in this round. Placeholder
examples below are illustrative only and are not real secrets or real hosts.

### Confirmed (evidenced in built infra files)

| Variable / setting | Purpose | Required vs. optional / default | Safe placeholder example | Evidence |
|---|---|---|---|---|
| `HOST` | Bind address for the backend process | Optional; default `0.0.0.0` (`Dockerfile:15`, `DEPLOYMENT.md:22`) | `0.0.0.0` | `Dockerfile:4` documents `HOST` (default `0.0.0.0`); `Dockerfile:15` sets `ENV HOST=0.0.0.0`; `DEPLOYMENT.md:21-22` repeats the default |
| `PORT` | Bind port for the backend process; respects a runtime-injected `$PORT` | Optional; default `8000` — do NOT treat as required (`Dockerfile:16`, `DEPLOYMENT.md:23`) | `8000` | `Dockerfile:4` documents `PORT` (default `8000`); `Dockerfile:13-16` sets `PORT=8000` and notes hosts may override; `Dockerfile:21-23` healthcheck reads `$PORT` with `8000` fallback; `DEPLOYMENT.md:23` notes many hosts inject their own `$PORT` |
| Start command `python _framework/http_server.py` | Backend entrypoint (not an env var; listed to anchor the contract) | Fixed by the export runtime contract | `python _framework/http_server.py` | `Dockerfile:3`, `Dockerfile:25` (`CMD ["python", "_framework/http_server.py"]`); `DEPLOYMENT.md:16`, `DEPLOYMENT.md:20` |
| Health endpoint `GET /_framework/health` | Liveness/readiness check returning HTTP 200 JSON (not an env var) | Fixed by the export runtime contract | `GET /_framework/health` | `Dockerfile:5`, `Dockerfile:22-23` (HEALTHCHECK); `DEPLOYMENT.md:24` |
| `EXPOSE 8000` | Container metadata documenting the default port (not an env var) | Default only; runtime `$PORT` may differ | `8000` | `Dockerfile:18`; `DEPLOYMENT.md` Option B1 describes `EXPOSE 8000` with runtime override |

No other environment variable is confirmed by the `Dockerfile`. In
particular, the `Dockerfile` sets only `HOST` and `PORT` (`Dockerfile:15-16`).

### Assumed / unconfirmed (explicitly NOT architect-confirmed facts)

| Name | Status | Why it is not confirmed | Safe placeholder example |
|---|---|---|---|
| Frontend API base URL variable (exact name unknown) | Assumed/generic only | This guide's wiring section ("How frontend and backend connect") describes configuring an API base URL via environment/host settings but does not evidence one exact variable name in any built artifact audited here. Do not invent a name; use whatever exact name the frontend build/host actually provides, if any. | `https://example.invalid` (placeholder only) |
| `TITANKRON_PUBLIC_URL` | Unconfirmed | Mentioned in the prior version of this guide (`DEPLOYMENT.md:25-26`) but not evidenced in the `Dockerfile` or any other built artifact audited here. Listed here only to flag it as unconfirmed; do not rely on it as a confirmed contract. | `https://example.invalid` (placeholder only) |
| `TITANKRON_LOG_INGEST_URL` | Unconfirmed | Mentioned in the prior version of this guide (`DEPLOYMENT.md:27`) but not evidenced in the `Dockerfile` or any other built artifact audited here. | `https://example.invalid` (placeholder only) |
| `TITANKRON_LOG_INGEST_TOKEN` | Unconfirmed | Mentioned in the prior version of this guide (`DEPLOYMENT.md:28`) but not evidenced in the `Dockerfile` or any other built artifact audited here. Never commit a real value; if a host provides one, set it only in backend host settings. | `example-placeholder-token` (placeholder only, not a real secret) |

### Where to set variables (host-agnostic, no provider lock-in)

- All-in-one (frontend + backend together, Option B1): set `HOST`/`PORT`
  in the container/host runtime environment (e.g. `docker run -e PORT=8000 -e HOST=0.0.0.0`, or the host's env settings). If the platform injects
  `$PORT`, leave `PORT` unset/overridden by the platform — it is optional
  with default `8000`. The frontend API base URL can be empty/relative
  (same origin) in this mode.
- Split-hosted (Option B2): set `HOST`/`PORT` only on the backend host;
  set the frontend API base URL (exact name per the frontend's actual
  wiring — see Assumed above) in the frontend host's settings to the
  backend's public base URL, using a placeholder-style example such as
  `https://example.invalid` until a real public URL is known.
- Frontend alone (Option A): no backend `HOST`/`PORT` and no Python
  process are needed on the static host; only the frontend API base URL
  setting applies, and only if a separately hosted backend is used.

Empty `bridge_log_index` / `server_bridge_log_index` before deployment is
normal pre-deploy Stage 1 state, not a blocker for this documentation.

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
