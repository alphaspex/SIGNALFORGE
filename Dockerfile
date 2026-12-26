# Ephemeral Decision Auction Room - single container, same-origin UI + backend
FROM python:3.12-slim

ENV HOST=0.0.0.0 \
    PORT=8080 \
    DATABASE_PATH=/tmp/ephemeral_auction.db \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    TITANKRON_FRONTEND_DIR=/app/frontend

WORKDIR /app

COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app

EXPOSE 8080

HEALTHCHECK --interval=2s --timeout=2s --start-period=2s --retries=10 CMD-SHELL python -c "import os,urllib.request; p=os.environ.get('PORT','8080'); urllib.request.urlopen(f'http://127.0.0.1:{p}/health',timeout=2)" || python -c "import os,urllib.request; p=os.environ.get('PORT','8080'); urllib.request.urlopen(f'http://127.0.0.1:{p}/_framework/health',timeout=2)"

STOPSIGNAL SIGTERM

CMD ["python", "backend/_framework/http_server.py"]
