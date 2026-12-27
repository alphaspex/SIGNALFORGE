FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8080 \
    DB_FILE=/tmp/agent-ops/agent_ops.db

WORKDIR /app

RUN groupadd --system appuser && useradd --system --gid appuser --create-home appuser \
    && mkdir -p /tmp/agent-ops \
    && chown -R appuser:appuser /tmp/agent-ops

COPY backend/ ./backend/
COPY frontend/ ./frontend/

RUN chown -R appuser:appuser /app /tmp/agent-ops

USER appuser

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.environ.get('PORT','8080')+'/_framework/health', timeout=4)" || exit 1

CMD ["python", "backend/_framework/http_server.py"]
