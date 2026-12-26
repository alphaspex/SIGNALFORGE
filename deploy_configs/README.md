# Ledgerwise AI SDR — Deployment Configs

This directory contains containerized deployment configuration for the Ledgerwise AI SDR Platform.

## Files

- `Dockerfile` — Production container image for the Python backend (serves API + static frontend).
- `docker-compose.yml` — Orchestrates the app container and a PostgreSQL 15 database.
- `requirements.txt` — Python dependencies (psycopg2-binary).
- `.env.example` — Copy to `.env` and fill in real values before deploying.
- `.dockerignore` — Files excluded from the Docker build context.

## Deploy

1. Copy `.env.example` to `.env` and set secure values.
2. Run `docker compose up -d --build`.
3. The app will be available at `http://localhost:8000` (or the PORT you set).

The client deploys to their chosen host using standard Docker tooling.