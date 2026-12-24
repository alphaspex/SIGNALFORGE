# Todo App - TitanKron V0.9 backend + static frontend
# Start command matches exported layout: python backend/_framework/http_server.py
# The framework server binds HOST/PORT and serves ../frontend automatically
# when present (or TITANKRON_FRONTEND_DIR is set). SQLite is created on
# startup by the backend code and is intentionally non-persistent:
# no VOLUME is declared and no database file is copied into the image.
# Admin is seeded on startup by backend code from ADMIN_EMAIL/ADMIN_PASSWORD/
# ADMIN_NAME env vars when set; no admin credentials are baked into the image.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HOST=0.0.0.0 \
    PORT=8000 \
    TITANKRON_FRONTEND_DIR=/app/frontend

WORKDIR /app

# No third-party dependencies declared (declared_imports is empty);
# requirements.txt is kept for explicitness / future additions.
COPY requirements.txt ./requirements.txt
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY backend ./backend
COPY frontend ./frontend

RUN useradd --create-home --uid 10001 appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen(f\"http://127.0.0.1:{os.environ.get('PORT','8000')}/_framework/health\", timeout=4)"

CMD ["python", "backend/_framework/http_server.py"]
