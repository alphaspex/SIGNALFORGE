# Ephemeral Decision Auction Room

Time-boxed collaborative decision service: create a short-lived room, submit
items, bid limited points, vote, and finalize a deterministic allocation
before the room expires. **All state is ephemeral** - restarting the
container removes every room, user, bid, vote, and audit record.

## Quick start (single container, no volumes)

```bash
docker build -t ephemeral-auction .
docker run --rm --name ephemeral-auction -p 8080:8080 ephemeral-auction
# Host-provided port: docker run --rm -e PORT=9000 -p 9000:9000 ephemeral-auction
```

Or with Compose (optional):

```bash
docker compose up --build
```

- UI: http://localhost:8080/
- Health check: http://localhost:8080/health (framework fallback: `/_framework/health`)
- One exposed port (8080), same origin for UI and backend, no external
  database / cache / queue / auth / analytics services.

Stop gracefully (SIGTERM is the container stop signal):

```bash
docker stop ephemeral-auction
```

## Environment variables

| Variable | Default | Meaning |
|---|---|---|
| `HOST` | `0.0.0.0` | Bind address |
| `PORT` | `8080` | Single exposed port |
| `DATABASE_PATH` | `/tmp/ephemeral_auction.db` | Non-persistent SQLite path (ephemeral storage only) |
| `LOG_LEVEL` | `INFO` | Structured log level; no secrets are logged |
| `TITANKRON_FRONTEND_DIR` | unset | Optional override for static frontend directory |

Copy `.env.example` to `.env` for local runs. Never commit real secrets.

## Local run without Docker

```bash
python backend/_framework/http_server.py   # binds HOST/PORT, serves frontend/ if present
```

## Demo flow

```bash
bash scripts/demo.sh          # health check + guided curl steps
# or manually:
# 1. Open http://localhost:8080/ and create a room (owner)
# 2. Share the join code; participants join up to capacity (overflow rejected)
# 3. Submit items, place bids within budget (Bidding phase)
# 4. Lock bidding -> Voting phase; cast one vote per eligible item
# 5. Finalize (deterministic, idempotent - finalize twice, same result)
# 6. Export room state (owner/moderator) before or after closure
# 7. Restart container: docker restart ephemeral-auction  -> all data gone
```

Exact API routes/payloads are defined in `routes.json` (single source of truth).

## Tests

```bash
# Static/deployment checks (no server needed):
python -m unittest tests.test_acceptance -v
# Integration checks against a running container:
BASE_URL=http://127.0.0.1:8080 python -m unittest tests.test_acceptance.IntegrationHealthTest -v
```

Coverage: health check, single-port/no-volume Dockerfile invariants,
capacity overflow, concurrent atomic bids, budget exceed across items,
wrong-phase bid/vote rejection, TTL expiry read-only, deterministic
idempotent finalize, cross-room denial, observer read-only, export
before/after closure, restart non-persistence (see test docstrings;
behavioral scenarios run against the live API when `BASE_URL` is set).

## Known limitations

- Ephemeral by design: no persistence across restart/replacement, no volumes.
- Updates appear via polling (about 1s); no websockets/external pub-sub.
- Rate limiting is in-process/in-memory only (single container).
- SQLite file lives in container `/tmp`; do not mount it to durable storage.
- Single instance only: scaling to multiple containers would split state.
