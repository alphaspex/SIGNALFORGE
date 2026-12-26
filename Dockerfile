# Ephemeral Decision Auction Room - single container, same-origin UI + backend
FROM python:3.12-slim

ENV HOST=0.0.0.0 \
    PORT=8080 \
    DATABASE_PATH=/tmp/ephemeral_auction.db \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app

EXPOSE 8080

HEALTHCHECK --interval=3s --timeout=2s --start-period=3s --retries=6 CMD python -c "import os,sys,urllib.request; p=os.environ.get('PORT','8080'); ok=False
for path in ('/health','/_framework/health'):
 try:
  ok=urllib.request.urlopen('http://127.0.0.1:'+p+path,timeout=2).status==200
 except Exception:
  ok=False
 if ok: break
sys.exit(0 if ok else 1)"

STOPSIGNAL SIGTERM

CMD ["python", "backend/_framework/http_server.py"]
