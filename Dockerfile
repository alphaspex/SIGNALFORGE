FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends libpq5 && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV HOST=0.0.0.0
ENV PORT=8000
ENV DATABASE_URL=""

EXPOSE 8000

CMD ["python", "backend/_framework/http_server.py"], "healthcheck": {"test": ["CMD", "curl", "-f", "http://localhost:8000/_framework/health"], "interval": "30s", "timeout": "10s", "retries": 3}