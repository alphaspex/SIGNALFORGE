# Team Task Tracker - backend (serves static frontend when present)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8080 \
    TITANKRON_FRONTEND_DIR=/app/frontend

WORKDIR /app

# No external Python libraries are declared (declared_imports.libraries = []),
# so this install is a no-op today but keeps the build reproducible if
# requirements.txt later gains pinned dependencies.
COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Exported TitanKron layout: backend/ (Python server) + frontend/ (static UI)
COPY backend ./backend
COPY frontend ./frontend

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen(f\"http://127.0.0.1:{os.environ.get('PORT','8080')}/_framework/health\", timeout=4)" || exit 1

# Binds HOST/PORT from the environment; SQLite DB is created on startup
# (non-persistent in this image - mount a volume / set the DB path env
# if persistence is ever required). Admin seed is read from
# ADMIN_EMAIL / ADMIN_PASSWORD / ADMIN_NAME at startup.
CMD ["python", "backend/_framework/http_server.py"]
