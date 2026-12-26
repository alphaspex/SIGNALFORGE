# Ephemeral Decision Auction Room - single container, same-origin UI + backend
FROM python:3.12-slim

ENV HOST=0.0.0.0 \
    PORT=8080 \
    DATABASE_PATH=/tmp/ephemeral_auction.db \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    TITANKRON_FRONTEND_DIR=/app/

WORKDIR /app

COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app

EXPOSE 8080

HEALTHCHECK --interval=3s --timeout=2s --start-period=5s --retries=10 CMD sh -c "python -c \"import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.environ.get('PORT','8080')+'/health',timeout=2)\" || python -c \"import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.environ.get('PORT','8080')+'/_framework/health',timeout=2)\""

STOPSIGNAL SIGTERM

CMD ["python", "backend/_framework/http_server.py"]
