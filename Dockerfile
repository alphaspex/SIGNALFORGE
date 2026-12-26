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

# No third-party dependencies are declared (see requirements.txt);
# copy manifests first for layer caching, then the application.
COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt || true

COPY . /app

EXPOSE 8080

# Healthy within 30s: infra_orders require GET /health; the TitanKron
# framework healthcheck is GET /_framework/health - accept either.
HEALTHCHECK --interval=5s --timeout=3s --start-period=10s --retries=6 \
  CMD python -c "import os,urllib.request; p=os.environ.get('PORT','8080'); [urllib.request.urlopen(f'http://127.0.0.1:{p}{path}', timeout=2) for path in ('/health','/_framework/health') if _ok(path)]" 2>/dev/null || python -c "import os,sys,urllib.request; p=os.environ.get('PORT','8080'); ok=False
for path in ('/health','/_framework/health'):
    try:
        urllib.request.urlopen(f'http://127.0.0.1:{p}{path}', timeout=2); ok=True; break
    except Exception: pass
sys.exit(0 if ok else 1)"

STOPSIGNAL SIGTERM

# TitanKron exported layout: backend serves frontend/ automatically when present
# (same origin/port, /api/* precedence handled by the framework server).
CMD ["python", "backend/_framework/http_server.py"]
