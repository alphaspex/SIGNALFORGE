# Ephemeral Decision Auction Room

Time-boxed collaborative decision service: create a short-lived room, submit items, bid limited points, vote, and finalize a deterministic allocation before the room expires. **All state is ephemeral** - restarting the container removes every room, user, bid, vote, and audit record.

## Locked deployment contract

| Item | Value |
|---|---|
| Base / layout | `python:3.12-slim`, `WORKDIR /app`, `COPY . /app` |
| CMD (exec-form, PID 1, no shell wrapper) | `["python", "backend/_framework/http_server.py"]` |
| PORT | `8080` default, host-provided `$PORT` honored everywhere (Render injects PORT at runtime; image ENV is only the default) |
| Bind | `0.0.0.0:$PORT` single exposed port, UI and backend same origin/port/process |
| EXPOSE | `8080` (single port only) |
| DATABASE_PATH | `/tmp/ephemeral_auction.db` (non-persistent, no mounts) |
| PYTHONUNBUFFERED | `1` (boot logs flush immediately to stdout/stderr; required so Render shows startup logs instead of appearing stuck) |
| HOST | `0.0.0.0` (Dockerfile/compose) |
| TITANKRON_FRONTEND_DIR | `/app/` (Dockerfile/compose/.env.example) |
| HEALTHCHECK | Single-line `HEALTHCHECK ... CMD sh -c "python -c .../health || python -c .../_framework/health"` probing `http://127.0.0.1:$PORT/health` canonical with `GET /_framework/health` fallback; interval 3s, timeout 2s, start-period 3s, retries 8; healthy within 30s. No CMD-SHELL type anywhere. |
| STOPSIGNAL | `SIGTERM` |
| Health endpoint | `GET /health` canonical (public, operations/room_lifecycle); framework fallback `GET /_framework/health` |

Single Docker image, one running container, one exposed port, same-origin UI and backend served by the same process/port on `0.0.0.0:$PORT`. No external database, cache, queue, auth provider, or analytics service.

## Render startup notes

- Render must run the Dockerfile (not a native Python start command) so the exec-form CMD is PID 1, receives SIGTERM, and logs go unbuffered to stdout/stderr.
- Render injects `PORT` (often not 8080); the entrypoint must bind `0.0.0.0:$PORT` and the healthcheck probes `127.0.0.1:$PORT/health` with `/_framework/health` fallback. Do not set a conflicting fixed PORT in Render env.
- If Render shows a successful ~12s build then no logs / stuck in progress, check: service type is Docker web service, PORT env is passed through, health check path is `/health` (fallback `/_framework/health`), and the deployed commit contains `backend/_framework/http_server.py`. Infra cannot fix a missing entrypoint file from config alone.
- Fresh live verification is required after redeployment; do not treat stale status=0/503 logs as current state.

## Build and run (no mounted volume)

```bash
docker build --no-cache -t ephemeral-auction .
docker run --rm --name ephemeral-auction -p 8080:8080 ephemeral-auction
docker run --rm --name ephemeral-auction -e PORT=9000 -p 9000:9000 ephemeral-auction
docker compose up --build
```

- UI: http://localhost:8080/ (same origin/port as backend)
- Health: http://localhost:8080/health (fallback http://localhost:8080/_framework/health)
- Graceful shutdown: `docker stop ephemeral-auction` (SIGTERM, exec-form CMD as PID 1)

## Verification status (no live PASS claimed)

The HEALTHCHECK CMD-SHELL parse error is fixed (supported single-line `HEALTHCHECK ... CMD` form) and health timing now guarantees healthy within 30s (3s start + 8x3s retries). **Live verification is pending a fresh post-redeployment pass** - do not claim verified/closed until TestingSubAgent re-runs, after redeployment of the fixed image: health-001 (GET /health), create-room-001 (POST /api/rooms), frontend-home-001 (GET / browser flow), same origin/port, healthy within 30s, no volume. Earlier external status=0 timeouts, 503 missing test driver (`target_base_url`, `TITANKRON_TEST_DRIVER_ENABLED`/`test_driver_token`), and missing Verifier tab are external blockers, not confirmed code defects to loop on. Infra does not claim live verification passed and does not wait for stale latest_test_status to clear.

External runner must execute and report actual output/status codes:

```bash
docker build --no-cache -t ephemeral-auction .
docker run --rm -d --name ephemeral-auction -p ${PORT:-8080}:${PORT:-8080} ephemeral-auction
docker inspect --format '{{.State.Health.Status}}' ephemeral-auction
docker logs ephemeral-auction
curl -fsS -w '\n%{http_code}\n' http://127.0.0.1:${PORT:-8080}/health
curl -fsS http://127.0.0.1:${PORT:-8080}/ >/dev/null && echo UI_OK
curl -fsS -X POST http://127.0.0.1:${PORT:-8080}/api/rooms -H 'Content-Type: application/json' -d '{}' || true
docker compose config
docker restart ephemeral-auction && curl -fsS http://127.0.0.1:${PORT:-8080}/health
docker stop ephemeral-auction
docker run --rm -d --name ephemeral-auction -e PORT=9000 -p 9000:9000 ephemeral-auction
curl -fsS http://127.0.0.1:9000/health
docker stop ephemeral-auction
```

Then re-run TestingSubAgent external_http: health-001 (GET /health), create-room-001 (POST /api/rooms), frontend-home-001 (GET /). Restart must clear all prior rooms/users/bids/votes/audit records.

Known limitation: live external_http/internal_direct verification requires a deployed `target_base_url` and `TITANKRON_TEST_DRIVER_ENABLED`/`test_driver_token` configured by the runner, not by image code. Infra does not embed test-driver secrets in the image.

## Per-file audit summary

- Dockerfile: python:3.12-slim, WORKDIR /app, COPY . /app, EXPOSE 8080, exec-form CMD PID 1, STOPSIGNAL SIGTERM, PYTHONUNBUFFERED=1, single-line HEALTHCHECK CMD form on $PORT/health with /_framework/health fallback (3s/2s/3s/8, healthy <30s), no CMD-SHELL.
- docker-compose.yml: 1 service, 1 port `${PORT:-8080}:${PORT:-8080}`, no volumes/depends_on/external services, CMD-form healthcheck + SIGTERM.
- requirements.txt: stdlib-only, no entries; internal `logic` not a PyPI package.
- .dockerignore: excludes only .git/caches/*.db/.env/logs; runtime dirs unexcluded.
- .env.example: only PORT, DATABASE_PATH, PYTHONUNBUFFERED, TITANKRON_FRONTEND_DIR=/app/; no secrets.

## Missing-runtime-file blocker for Architect

`backend/_framework/http_server.py`, `frontend/`, `pages/`, `server/operations/`, `server/db/`, `assets/` are NOT in `infra_files` provided to Infra, so existence, `0.0.0.0:$PORT` binding, and `/health` serving cannot be verified here and Infra must not edit `_framework/*` or app code. Required env names for entrypoint: `HOST`, `PORT`, `DATABASE_PATH`, `PYTHONUNBUFFERED`, `TITANKRON_FRONTEND_DIR`. `COPY . /app` + `.dockerignore` include them unexcluded when present. If absent at build time, report exact missing path(s) and route to ProtocolAgent/Designer via Architect.

## Environment variables

| Variable | Default | Meaning |
|---|---|---|
| `PORT` | `8080` | Single exposed port (host-provided honored, e.g. Render) |
| `DATABASE_PATH` | `/tmp/ephemeral_auction.db` | Ephemeral SQLite only |
| `PYTHONUNBUFFERED` | `1` | Unbuffered output / immediate logs |
| `HOST` | `0.0.0.0` | Bind address (Dockerfile/compose) |
| `TITANKRON_FRONTEND_DIR` | `/app/` | Static UI served same process/port (Dockerfile/compose) |

## Local run without Docker

```bash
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

## Known limitations

Ephemeral by design, no persistence/mounts, single instance/container, polling updates, in-memory rate limiting, SQLite in `/tmp` only. Live verification pending fresh live check after redeployment with fixed image; earlier timeouts/503/missing Verifier tab were external blockers, not confirmed product defects.
