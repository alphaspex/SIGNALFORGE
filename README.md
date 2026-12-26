# Ephemeral Decision Auction Room

Time-boxed collaborative decision service: create a short-lived room, submit
items, bid limited points, vote, and finalize a deterministic allocation
before the room expires. **All state is ephemeral** - restarting the
container removes every room, user, bid, vote, and audit record.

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
- Container binds `0.0.0.0:$PORT` (PORT read at startup, not baked at build) and becomes healthy within 30s via HEALTHCHECK on `127.0.0.1:${PORT:-8080}/health`.

Stop gracefully (SIGTERM is the container stop signal):

```bash
docker stop ephemeral-auction
```

## Live verification (external runner must execute; do not claim without output)

```bash
docker build --no-cache -t ephemeral-auction .
docker run --rm -d --name ephemeral-auction -p ${PORT:-8080}:${PORT:-8080} ephemeral-auction
docker inspect --format '{{.State.Health.Status}}' ephemeral-auction  # healthy within 30s
docker logs ephemeral-auction  # server listening on 0.0.0.0:$PORT
curl -fsS http://127.0.0.1:${PORT:-8080}/health
curl -fsS http://127.0.0.1:${PORT:-8080}/ >/dev/null && echo UI_OK
curl -fsS -X POST http://127.0.0.1:${PORT:-8080}/api/rooms -H 'Content-Type: application/json' -d '{}' || true  # record exact status/body; payload per routes.json
docker compose config  # exactly 1 service, 1 port, 0 mounts
docker restart ephemeral-auction && curl -fsS http://127.0.0.1:${PORT:-8080}/health  # prior rooms/sessions gone
docker stop ephemeral-auction  # SIGTERM graceful
```

## Static verification (InfraSubAgent, this round)

Verified without live Docker in this JSON-only context (no live build claimed):
- Dockerfile: python:3.12-slim, WORKDIR /app, COPY . /app, single EXPOSE 8080, no VOLUME, HOST=0.0.0.0, PORT=8080, DATABASE_PATH=/tmp/ephemeral_auction.db, PYTHONUNBUFFERED=1, STOPSIGNAL SIGTERM, exec-form CMD backend/_framework/http_server.py, single-line HEALTHCHECK 2s/2s/2s/10 on ${PORT:-8080}/health with /_framework/health fallback (<30s).
- docker-compose.yml: exactly 1 service, 1 port ${PORT:-8080}:${PORT:-8080}, env PORT/DATABASE_PATH consistent, no volumes/depends_on/external services.
- requirements.txt: stdlib-only, no entries (declared 'logic' is internal, not PyPI); pip install cannot hang on network/external clients.
- .dockerignore: excludes .git/caches/*.db/.env/logs only; does not exclude backend/, frontend/, server/, pages/, assets/ or runtime JSON.
- No startup step in infra files runs migrations, network calls, or prompts; startup is solely the framework server process.
- BLOCKER TO CONFIRM EXTERNALLY: backend/_framework/http_server.py existence, 0.0.0.0:$PORT binding, and /health serving are framework-owned and not present in infra_files list provided here; if that file is missing or binds 127.0.0.1 only, Architect must route to ProtocolAgent - Infra must not edit _framework/*.

## Environment variables

| Variable | Default | Meaning |
|---|---|---|
| `PORT` | `8080` | Single exposed port (runtime, host-provided honored) |
| `DATABASE_PATH` | `/tmp/ephemeral_auction.db` | Non-persistent SQLite path (ephemeral storage only) |
| `PYTHONUNBUFFERED` | `1` | Unbuffered Python output for prompt logs |

Copy `.env.example` to `.env` for local runs. Never commit real secrets.

## Local run without Docker

```bash
python backend/_framework/http_server.py   # binds 0.0.0.0:$PORT, serves frontend/ if present
```

## Demo flow

```bash
bash scripts/demo.sh          # health check + guided curl steps
```

1. Open http://localhost:8080/ and create a room (owner)
2. Share the join code; participants join up to capacity (overflow rejected)
3. Submit items, place bids within budget (Bidding phase)
4. Lock bidding -> Voting phase; cast one vote per eligible item
5. Finalize (deterministic, idempotent - finalize twice, same result)
6. Export room state (owner/moderator) before or after closure
7. Restart container: `docker restart ephemeral-auction` -> all data gone

Exact API routes/payloads are defined in `routes.json` (single source of truth).

## Tests

```bash
python -m unittest tests.test_acceptance -v
BASE_URL=http://127.0.0.1:8080 python -m unittest tests.test_acceptance.IntegrationHealthTest -v
```

## Known limitations

- Ephemeral by design: no persistence across restart/replacement, no mounts.
- Updates appear via polling (about 1s); no websockets/external pub-sub.
- Rate limiting is in-process/in-memory only (single container).
- SQLite file lives in container `/tmp`; do not mount it to durable storage.
- Single instance only: scaling to multiple containers would split state.
