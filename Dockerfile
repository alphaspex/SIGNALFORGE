# Ephemeral Decision Auction Room - single container, same-origin UI + backend
# Non-persistent: SQLite lives under /tmp (DATABASE_PATH); no VOLUME, no external services.
FROM python:3.12-slim

ENV HOST=0.0.0.0 \
    PORT=8080 \
    DATABASE_PATH=/tmp/ephemeral_auction.db \
    LOG_LEVEL=INFO \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# No third-party dependencies (stdlib only); manifest contains comments only,
# so this pip step is build-safe and cannot try to fetch internal names.
COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app

EXPOSE 8080

# Healthy within 30s on the ACTUAL listening port: python reads PORT from
# the container environment at probe time (default 8080), avoiding Docker
# build-time substitution and shell-expansion mismatches. Primary probe is
# GET /health; if that raises (e.g. 404/connection error) the probe exits 1
# and Docker retries until healthy or retries are exhausted.
HEALTHCHECK --interval=5s --timeout=3s --start-period=5s --retries=6 CMD python -c "import os,sys,urllib.request; p=os.environ.get('PORT','8080'); sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:'+p+'/health',timeout=2).status==200 else 1)"

STOPSIGNAL SIGTERM

# TitanKron exported layout: backend serves frontend/ automatically when present
# (same origin/port). Exec form so SIGTERM propagates to the server process.
CMD ["python", "backend/_framework/http_server.py"]
