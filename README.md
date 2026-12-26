# Ephemeral Decision Auction Room

Time-boxed collaborative decision service: create a short-lived room, submit items, bid limited points, vote, and finalize a deterministic allocation before the room expires. **All state is ephemeral** - restarting the container removes every room, user, bid, vote, and audit record.

## Render :10000/health root cause (static trace, no live claim)

Startup chain now: `CMD ["python","entrypoint.py"]` (PID 1) -> starts `backend/_framework/http_server.py` as child on a free loopback port -> entrypoint binds public `0.0.0.0:$PORT` -> `GET /health` answered by entrypoint -> all other requests proxied unchanged to child.

Root cause found: the framework server log `Serving standalone product ... on http://0.0.0.0:10000` only proves the socket binds the host-provided PORT. The only guaranteed framework health route is `GET /_framework/health`; bare `GET /health` is not guaranteed by `_framework/http_server.py` unless `routes.json` dispatch reaches `operations/room_lifecycle`. Render performs its own independent `GET :10000/health` check, so a 404 there fails deployment even though the process is listening. The previous Docker HEALTHCHECK fallback to `/_framework/health` masked this locally (container healthy, Render check failing). Fixing only HEALTHCHECK text was therefore insufficient.

Fix at infra-owned deployment layer (no `_framework/*` edit, no new public route beyond canonical `GET /health`): `entrypoint.py` guarantees `GET /health` returns 200 JSON on the single bound port once child `/_framework/health` is ready, with no auth/session/DB dependency, while proxying `/_framework/health`, `/`, static UI and `/api/*` unchanged. Image `PORT=8080` ENV default removed so it cannot shadow runtime host PORT; entrypoint and probes use runtime `$PORT` (8080 only if unset). `EXPOSE 8080` remains documentation of the default single port.

## Locked deployment contract

| Item | Value |
|---|---|
| Base / layout | `python:3.12-slim`, `WORKDIR /app`, `COPY . /app` |
| CMD (exec-form, PID 1, no shell wrapper) | `["python", "entrypoint.py"]` -> child `backend/_framework/http_server.py` |
| PORT | Host-provided `$PORT` honored everywhere (e.g. Render 10000); `8080` only when unset. No image PORT default. |
| Bind | Entrypoint `0.0.0.0:$PORT` single exposed port, UI+backend same origin/port/process (child loopback-only internal) |
| EXPOSE | `8080` (single port only, documentation/default) |
| DATABASE_PATH | `/tmp/ephemeral_auction.db` (non-persistent, no mounts) |
| PYTHONUNBUFFERED | `1` |
| HOST | `0.0.0.0` public bind; child forced `127.0.0.1` internal |
| TITANKRON_FRONTEND_DIR | `/app/` |
| HEALTHCHECK | Single-line `HEALTHCHECK ... CMD sh -c ".../$PORT/health || .../$PORT/_framework/health"`; 3s/2s/3s/8, healthy within 30s. Never the unsupported shell-type form. |
| STOPSIGNAL | `SIGTERM` (entrypoint forwards to child) |
| Health endpoints | `GET /health` canonical guaranteed by entrypoint; `GET /_framework/health` proxied framework fallback |

Single Docker image, one running container, one exposed port, same-origin UI and backend. No external database, cache, queue, auth provider, or analytics service. No volume mounts; restart clears all rooms/users/bids/votes/audit records.

## Build and run

```bash
docker build --no-cache -t ephemeral-auction .
docker run --rm --name ephemeral-auction -p 8080:8080 ephemeral-auction
docker run --rm --name ephemeral-auction -e PORT=10000 -p 10000:10000 ephemeral-auction
docker compose up --build
```

- UI: http://localhost:8080/ (same origin/port as backend)
- Health: http://localhost:8080/health (fallback http://localhost:8080/_framework/health)
- Graceful shutdown: `docker stop ephemeral-auction` (SIGTERM to PID 1 entrypoint, forwarded to child)

## Verification status (no live PASS claimed)

Live verification requires a fresh post-redeployment check on the host-provided port: `GET /health`, `GET /_framework/health`, `GET /`, `POST /api/rooms`, healthy within 30s, restart clears state, no volume. Do not claim verified until that external run reports actual output/status codes. Earlier external timeouts/503 missing test driver are external blockers, not confirmed code defects.

```bash
docker build --no-cache -t ephemeral-auction .
docker run --rm -d --name ephemeral-auction -e PORT=10000 -p 10000:10000 ephemeral-auction
docker inspect --format '{{.State.Health.Status}}' ephemeral-auction
docker logs ephemeral-auction
curl -fsS -w '\n%{http_code}\n' http://127.0.0.1:10000/health
curl -fsS http://127.0.0.1:10000/_framework/health
curl -fsS http://127.0.0.1:10000/ >/dev/null && echo UI_OK
curl -fsS -X POST http://127.0.0.1:10000/api/rooms -H 'Content-Type: application/json' -d '{}' || true
docker compose config
docker restart ephemeral-auction && curl -fsS http://127.0.0.1:10000/health
docker stop ephemeral-auction
```

## Environment variables

| Variable | Default | Meaning |
|---|---|---|
| `PORT` | host-provided, else `8080` | Single exposed port (Render injects e.g. 10000) |
| `DATABASE_PATH` | `/tmp/ephemeral_auction.db` | Ephemeral SQLite only |
| `PYTHONUNBUFFERED` | `1` | Unbuffered output / immediate logs |
| `HOST` | `0.0.0.0` | Public bind address |
| `TITANKRON_FRONTEND_DIR` | `/app/` | Static UI served same process/port |

## Local run without Docker

```bash
python entrypoint.py
# equivalent direct framework run (no /health guarantee):
python backend/_framework/http_server.py
```

## Demo flow

```bash
bash scripts/demo.sh
```

1. Create room (owner) 2. Join up to capacity 3. Submit items + bid (Bidding) 4. Lock bidding -> Voting, vote 5. Finalize (deterministic, idempotent) 6. Export (owner/moderator, before/after closure) 7. Restart container: all data gone. Exact routes/payloads in `routes.json`.

## Tests

```bash
python -m unittest tests.test_acceptance -v
BASE_URL=http://127.0.0.1:8080 python -m unittest tests.test_acceptance.IntegrationHealthTest -v
```

## Known limitations / blockers

Ephemeral by design, no persistence/mounts, single instance/container, polling updates, in-memory rate limiting, SQLite in `/tmp` only. `backend/_framework/http_server.py`, `frontend/`, `pages/`, `server/`, `assets/` are not in `infra_files` provided to Infra, so child existence/binding cannot be verified here and Infra must not edit `_framework/*`; entrypoint fails fast with a clear log if the child file is absent at build time. Entrypoint proxies by buffering each response (stdlib only, suitable for this JSON/static UI scale). Live verification pending fresh post-redeployment pass.
