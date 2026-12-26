# Ephemeral Decision Auction Room

Time-boxed collaborative decision service: create a short-lived room, submit items, bid limited points, vote, and finalize a deterministic allocation before the room expires. **All state is ephemeral** - restarting the container removes every room, user, bid, vote, and audit record.

## Quick start (single container, no mounts)

```bash
docker build -t ephemeral-auction .
docker run --rm --name ephemeral-auction -p 8080:8080 ephemeral-auction
# Host-provided port: docker run --rm -e PORT=9000 -p 9000:9000 ephemeral-auction
```

Or with Compose (optional):

```bash
docker compose up --build
```

- Entrypoint: `backend/_framework/http_server.py` via exec-form CMD `["python", "backend/_framework/http_server.py"]` (PID 1)
- UI: http://localhost:8080/
- Health check: http://localhost:8080/health (framework fallback: `/_framework/health`)
- One exposed port (8080 default; runtime `PORT` honored), same origin for UI and backend, no external database / cache / queue / auth / analytics services.
- Container binds `0.0.0.0:$PORT` and becomes healthy within 30s via HEALTHCHECK on `127.0.0.1:${PORT:-8080}/health`.

Stop gracefully (SIGTERM):

```bash
docker stop ephemeral-auction
```

## Live verification (external runner must execute; do not claim without output)

Docker tooling is unavailable in this JSON-only Infra context, so no live PASS is claimed here. The external runner / TestingSubAgent (with target_base_url configured) must execute:

```bash
docker build --no-cache -t ephemeral-auction .
docker run --rm -d --name ephemeral-auction -p ${PORT:-8080}:${PORT:-8080} ephemeral-auction
docker inspect --format '{{.State.Health.Status}}' ephemeral-auction
curl -fsS http://127.0.0.1:${PORT:-8080}/health
curl -fsS http://127.0.0.1:${PORT:-8080}/ >/dev/null && echo UI_OK
curl -fsS -X POST http://127.0.0.1:${PORT:-8080}/api/rooms -H 'Content-Type: application/json' -d '{}' || true
docker compose config
docker restart ephemeral-auction && curl -fsS http://127.0.0.1:${PORT:-8080}/health
docker stop ephemeral-auction
# Host PORT override:
docker run --rm -d --name ephemeral-auction -e PORT=9000 -p 9000:9000 ephemeral-auction
curl -fsS http://127.0.0.1:9000/health
docker stop ephemeral-auction
```

Then trigger TestingSubAgent external_http health (route_id health) and create_room re-run against deployed target.

## Static verification (this round - files actually emitted)

- Dockerfile: python:3.12-slim, WORKDIR /app, COPY . /app, single EXPOSE 8080, no VOLUME, HOST=0.0.0.0, PORT=8080, DATABASE_PATH=/tmp/ephemeral_auction.db, PYTHONUNBUFFERED=1, TITANKRON_FRONTEND_DIR=/app/frontend, STOPSIGNAL SIGTERM, exec-form CMD backend/_framework/http_server.py, HEALTHCHECK 2s/2s/2s/10 on ${PORT:-8080}/health with /_framework/health fallback (<30s).
- docker-compose.yml: exactly 1 service, 1 port ${PORT:-8080}:${PORT:-8080}, no volumes/depends_on/external services.
- requirements.txt: stdlib-only, no entries (declared 'logic' is internal, not PyPI).
- .dockerignore: excludes .git/caches/*.db/.env/logs only; does not exclude backend/, frontend/, server/, pages/, assets/.
- No startup step runs migrations, network calls, or prompts.
- BLOCKER TO CONFIRM EXTERNALLY: backend/_framework/http_server.py existence, 0.0.0.0:$PORT binding, and /health serving are framework-owned and not in infra_files; if missing/misbound, Architect must route to ProtocolAgent - Infra must not edit _framework/*. Likewise frontend/ referenced by TITANKRON_FRONTEND_DIR=/app/frontend is not listed in infra_files provided to Infra, so its presence in build context cannot be verified here; COPY . /app + .dockerignore ensure it is included unexcluded when present. Report exact missing path backend/_framework/http_server.py and/or frontend/ if absent at build time instead of claiming PASS.

## Environment variables

| Variable | Default | Meaning |
|---|---|---|
| `PORT` | `8080` | Single exposed port (runtime, host-provided honored) |
| `DATABASE_PATH` | `/tmp/ephemeral_auction.db` | Non-persistent SQLite path (ephemeral only) |
| `PYTHONUNBUFFERED` | `1` | Unbuffered Python output |
| `HOST` | `0.0.0.0` | Bind address inside container (single-port contract) |
| `TITANKRON_FRONTEND_DIR` | `/app/frontend` | Static UI directory served by same process/port; present in image via `COPY . /app` when `frontend/` is in build context and not excluded by `.dockerignore` |

Copy `.env.example` to `.env` for local runs. Never commit real secrets.

## Local run without Docker

```bash
python backend/_framework/http_server.py
```

## Demo flow

```bash
bash scripts/demo.sh
```

1. Open http://localhost:8080/ and create a room (owner)
2. Share join code; participants join up to capacity (overflow rejected)
3. Submit items, place bids within budget (Bidding phase)
4. Lock bidding -> Voting phase; cast one vote per eligible item
5. Finalize (deterministic, idempotent)
6. Export room state (owner/moderator) before or after closure
7. Restart container: all data gone

Exact API routes/payloads are defined in `routes.json`.

## Tests

```bash
python -m unittest tests.test_acceptance -v
BASE_URL=http://127.0.0.1:8080 python -m unittest tests.test_acceptance.IntegrationHealthTest -v
```

## Known limitations

- Ephemeral by design: no persistence across restart, no mounts.
- Updates via polling (~1s); no websockets/external pub-sub.
- Rate limiting in-process/in-memory only (single container).
- SQLite in container `/tmp`; do not mount to durable storage.
- Single instance only.
